---
title: "Low Level Design — Migration Monolithe Bancaire → Microservices K8s"
mission: "mission-migration-monolithe-microservices-k8s-2026-05-29"
agent: "samourai-lld-writer"
created: 2026-05-29
updated: 2026-05-29
status: draft
inputs:
  - analyses/options-solution.md
  - analyses/options-securite.md
  - analyses/options-infra.md
  - analyses/options-donnees.md
  - analyses/options-integration.md
---

# Low Level Design — Migration Monolithe Bancaire vers Microservices Kubernetes

## Table des matières

1. [Structure projet Spring Boot](#1-structure-projet-spring-boot)
2. [Configuration Kubernetes](#2-configuration-kubernetes)
3. [Configuration Istio](#3-configuration-istio)
4. [Configuration Kafka / Strimzi](#4-configuration-kafka--strimzi)
5. [Configuration Keycloak](#5-configuration-keycloak)
6. [Configuration Vault](#6-configuration-vault)
7. [Configuration CI/CD](#7-configuration-cicd)
8. [Configuration PostgreSQL](#8-configuration-postgresql)
9. [Configuration Observabilité](#9-configuration-observabilité)
10. [Procédures opérationnelles](#10-procédures-opérationnelles)
11. [Exemples de code](#11-exemples-de-code)
12. [Checklist de validation](#12-checklist-de-validation)

---

## Rappel des décisions d'architecture

| Domaine | Décision |
|---------|----------|
| Stratégie de migration | Strangler Fig |
| Granularité | 9 services (1 par bounded context) |
| Communication | Hybride gRPC (sync) + Kafka (async) |
| Données | Database per Service (PostgreSQL), transition Shared DB + CDC |
| Sagas | Temporal (orchestrée) pour flux critiques |
| API Gateway | Kong (edge) + Istio (mesh) |
| IAM | Keycloak OAuth2/OIDC |
| Secrets | HashiCorp Vault |
| Réseau | Cilium eBPF + Istio mTLS |
| CI/CD | GitLab CI (self-hosted) + ArgoCD |
| Observabilité | Prometheus + Grafana + Loki + Tempo (stack LGTM) |
| Kafka | Strimzi (K8s Operator) |
| CDE PCI-DSS | Namespace dédié + node pool dédié + defense in depth |
| Registre conteneurs | Harbor (self-hosted) |
| Plateforme | Amazon EKS (3 AZ) |

---

## 1. Structure projet Spring Boot

### 1.1 Archétype Maven multi-module

Chaque microservice suit la même structure hexagonale. Un archétype Maven est fourni.

```
bank-service-archetype/
├── pom.xml                          # Parent POM (BOM)
├── service-domain/                  # Module domaine pur (aucune dépendance framework)
│   ├── pom.xml
│   └── src/main/java/com/bank/{service}/domain/
│       ├── model/                   # Entités, Value Objects, Agrégats
│       ├── port/
│       │   ├── in/                  # Ports d'entrée (use cases)
│       │   └── out/                 # Ports de sortie (repositories, event publishers)
│       ├── event/                   # Événements métier
│       └── exception/
├── service-application/             # Orchestration use cases
│   ├── pom.xml
│   └── src/main/java/com/bank/{service}/application/
│       ├── usecase/
│       └── dto/
├── service-infrastructure/          # Adaptateurs (DB, Kafka, gRPC, REST)
│   ├── pom.xml
│   └── src/main/java/com/bank/{service}/infrastructure/
│       ├── persistence/             # JPA / JDBC adapters
│       ├── messaging/               # Kafka producer/consumer
│       ├── grpc/                    # gRPC server/client stubs
│       ├── rest/                    # REST controllers (API externe)
│       ├── acl/                     # Anti-Corruption Layer vers monolithe
│       └── config/
├── service-boot/                    # Spring Boot application + configuration
│   ├── pom.xml
│   ├── src/main/java/com/bank/{service}/Boot.java
│   └── src/main/resources/
│       ├── application.yml
│       ├── application-dev.yml
│       ├── application-prod.yml
│       └── db/migration/           # Flyway migrations
└── service-contract/                # Contrats API (OpenAPI, Protobuf)
    ├── pom.xml
    └── src/main/
        ├── proto/                   # Fichiers .proto gRPC
        └── resources/openapi/       # Specs OpenAPI 3.x
```

### 1.2 Parent POM (BOM)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
    <modelVersion>4.0.0</modelVersion>

    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.4.1</version>
    </parent>

    <groupId>com.bank</groupId>
    <artifactId>bank-services-bom</artifactId>
    <version>1.0.0-SNAPSHOT</version>
    <packaging>pom</packaging>

    <properties>
        <java.version>21</java.version>
        <spring-cloud.version>2024.0.0</spring-cloud.version>
        <grpc-spring.version>3.1.0.RELEASE</grpc-spring.version>
        <protobuf.version>4.28.3</protobuf.version>
        <flyway.version>10.22.0</flyway.version>
        <resilience4j.version>2.2.0</resilience4j.version>
        <micrometer.version>1.14.2</micrometer.version>
        <temporal.version>1.25.2</temporal.version>
        <avro.version>1.12.0</avro.version>
        <mapstruct.version>1.6.3</mapstruct.version>
        <opentelemetry-bom.version>1.44.1</opentelemetry-bom.version>
    </properties>

    <dependencyManagement>
        <dependencies>
            <dependency>
                <groupId>org.springframework.cloud</groupId>
                <artifactId>spring-cloud-dependencies</artifactId>
                <version>${spring-cloud.version}</version>
                <type>pom</type>
                <scope>import</scope>
            </dependency>
            <dependency>
                <groupId>io.opentelemetry</groupId>
                <artifactId>opentelemetry-bom</artifactId>
                <version>${opentelemetry-bom.version}</version>
                <type>pom</type>
                <scope>import</scope>
            </dependency>
            <dependency>
                <groupId>io.temporal</groupId>
                <artifactId>temporal-sdk</artifactId>
                <version>${temporal.version}</version>
            </dependency>
            <dependency>
                <groupId>io.github.resilience4j</groupId>
                <artifactId>resilience4j-spring-boot3</artifactId>
                <version>${resilience4j.version}</version>
            </dependency>
        </dependencies>
    </dependencyManagement>

    <dependencies>
        <!-- Communs à tous les services -->
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-actuator</artifactId>
        </dependency>
        <dependency>
            <groupId>io.micrometer</groupId>
            <artifactId>micrometer-registry-prometheus</artifactId>
        </dependency>
        <dependency>
            <groupId>io.micrometer</groupId>
            <artifactId>micrometer-tracing-bridge-otel</artifactId>
        </dependency>
    </dependencies>
</project>
```

### 1.3 Configuration Spring Boot commune (`application.yml`)

```yaml
spring:
  application:
    name: ${SERVICE_NAME}
  profiles:
    active: ${SPRING_PROFILES_ACTIVE:dev}

  # Base de données
  datasource:
    url: jdbc:postgresql://${DB_HOST}:5432/${DB_NAME}
    username: ${DB_USERNAME}
    password: ${DB_PASSWORD}
    hikari:
      maximum-pool-size: 20
      minimum-idle: 5
      connection-timeout: 3000
      idle-timeout: 600000
      max-lifetime: 1800000
      leak-detection-threshold: 30000

  # Flyway
  flyway:
    enabled: true
    locations: classpath:db/migration
    baseline-on-migrate: true
    validate-on-migrate: true

  # Kafka
  kafka:
    bootstrap-servers: ${KAFKA_BOOTSTRAP_SERVERS}
    producer:
      acks: all
      retries: 3
      key-serializer: org.apache.kafka.common.serialization.StringSerializer
      value-serializer: io.confluent.kafka.serializers.KafkaAvroSerializer
      properties:
        enable.idempotence: true
        max.in.flight.requests.per.connection: 5
    consumer:
      group-id: ${spring.application.name}
      auto-offset-reset: earliest
      enable-auto-commit: false
      key-deserializer: org.apache.kafka.common.serialization.StringDeserializer
      value-deserializer: io.confluent.kafka.serializers.KafkaAvroDeserializer
      properties:
        isolation.level: read_committed
    properties:
      schema.registry.url: ${SCHEMA_REGISTRY_URL}
      specific.avro.reader: true
      security.protocol: SASL_SSL
      sasl.mechanism: SCRAM-SHA-512

  # Spring Security OAuth2
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: ${KEYCLOAK_URL}/realms/bank
          jwk-set-uri: ${KEYCLOAK_URL}/realms/bank/protocol/openid-connect/certs

# Actuator
management:
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,env
  endpoint:
    health:
      show-details: when_authorized
      probes:
        enabled: true
      group:
        readiness:
          include: db,kafka,diskSpace
        liveness:
          include: ping
  metrics:
    tags:
      application: ${spring.application.name}
      environment: ${ENVIRONMENT:dev}
  tracing:
    sampling:
      probability: 1.0

# Resilience4j
resilience4j:
  circuitbreaker:
    configs:
      default:
        sliding-window-size: 10
        failure-rate-threshold: 50
        wait-duration-in-open-state: 30s
        permitted-number-of-calls-in-half-open-state: 3
        slow-call-rate-threshold: 80
        slow-call-duration-threshold: 3s
  retry:
    configs:
      default:
        max-attempts: 3
        wait-duration: 500ms
        exponential-backoff-multiplier: 2
  timelimiter:
    configs:
      default:
        timeout-duration: 5s

# Logging
logging:
  level:
    root: INFO
    com.bank: DEBUG
    org.apache.kafka: WARN
  pattern:
    console: "%d{ISO8601} [%thread] [%X{traceId}/%X{spanId}] %-5level %logger{36} - %msg%n"
```

### 1.4 Dockerfile (distroless)

```dockerfile
# Build stage
FROM eclipse-temurin:21-jdk-alpine AS builder
WORKDIR /build
COPY . .
RUN ./mvnw -B -DskipTests package

# Runtime stage
FROM gcr.io/distroless/java21-debian12:nonroot
LABEL maintainer="bank-platform-team"
LABEL org.opencontainers.image.source="https://gitlab.internal/bank/services"

WORKDIR /app
COPY --from=builder /build/service-boot/target/*.jar app.jar

# Sécurité : non-root, read-only filesystem
USER nonroot:nonroot

ENV JAVA_OPTS="-XX:MaxRAMPercentage=75.0 \
  -XX:InitialRAMPercentage=50.0 \
  -XX:+UseG1GC \
  -XX:+UseStringDeduplication \
  -Djava.security.egd=file:/dev/./urandom \
  -Dspring.jmx.enabled=false"

EXPOSE 8080 9090 6565

ENTRYPOINT ["java", "-jar", "app.jar"]
```

---

## 2. Configuration Kubernetes

### 2.1 Namespaces

```yaml
# namespaces.yaml
---
apiVersion: v1
kind: Namespace
metadata:
  name: cde
  labels:
    istio.io/rev: stable
    pci-dss: "true"
    environment: production
  annotations:
    scheduler.alpha.kubernetes.io/node-selector: "node-pool=cde"
---
apiVersion: v1
kind: Namespace
metadata:
  name: bank-services
  labels:
    istio.io/rev: stable
    environment: production
---
apiVersion: v1
kind: Namespace
metadata:
  name: bank-infra
  labels:
    environment: production
```

### 2.2 Deployment type (service Paiements — CDE)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: paiements
  namespace: cde
  labels:
    app: paiements
    version: v1
    bounded-context: paiements
    pci-dss: "true"
spec:
  replicas: 3
  revisionHistoryLimit: 5
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app: paiements
  template:
    metadata:
      labels:
        app: paiements
        version: v1
        sidecar.istio.io/inject: "true"
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8080"
        prometheus.io/path: "/actuator/prometheus"
        vault.hashicorp.com/agent-inject: "true"
        vault.hashicorp.com/role: "paiements"
        vault.hashicorp.com/agent-inject-secret-db-creds: "database/creds/paiements-role"
        vault.hashicorp.com/agent-inject-template-db-creds: |
          {{- with secret "database/creds/paiements-role" -}}
          export DB_USERNAME="{{ .Data.username }}"
          export DB_PASSWORD="{{ .Data.password }}"
          {{- end -}}
    spec:
      serviceAccountName: paiements-sa
      automountServiceAccountToken: false
      terminationGracePeriodSeconds: 60
      securityContext:
        runAsNonRoot: true
        runAsUser: 65534
        fsGroup: 65534
        seccompProfile:
          type: RuntimeDefault
      # Node pool CDE dédié
      nodeSelector:
        node-pool: cde
      tolerations:
        - key: "pci-dss"
          operator: "Equal"
          value: "true"
          effect: "NoSchedule"
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels:
              app: paiements
      containers:
        - name: paiements
          image: harbor.internal/bank/paiements:1.0.0
          imagePullPolicy: Always
          ports:
            - name: http
              containerPort: 8080
              protocol: TCP
            - name: grpc
              containerPort: 6565
              protocol: TCP
          env:
            - name: SPRING_PROFILES_ACTIVE
              value: "prod"
            - name: SERVICE_NAME
              value: "paiements"
            - name: DB_HOST
              value: "paiements-db-pgbouncer.cde.svc.cluster.local"
            - name: DB_NAME
              value: "paiements_db"
            - name: KAFKA_BOOTSTRAP_SERVERS
              value: "bank-kafka-bootstrap.kafka-prod.svc.cluster.local:9093"
            - name: SCHEMA_REGISTRY_URL
              value: "http://schema-registry.kafka-prod.svc.cluster.local:8081"
            - name: KEYCLOAK_URL
              value: "https://keycloak.bank-infra.svc.cluster.local:8443"
            - name: ENVIRONMENT
              value: "production"
            - name: JAVA_OPTS
              value: "-XX:MaxRAMPercentage=75.0 -XX:+UseG1GC"
          resources:
            requests:
              cpu: "500m"
              memory: "1Gi"
            limits:
              cpu: "2000m"
              memory: "2Gi"
          startupProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8080
            initialDelaySeconds: 15
            periodSeconds: 5
            failureThreshold: 20
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8080
            periodSeconds: 10
            failureThreshold: 3
            timeoutSeconds: 3
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
            periodSeconds: 5
            failureThreshold: 3
            timeoutSeconds: 3
          lifecycle:
            preStop:
              exec:
                command: ["sh", "-c", "sleep 10"]
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir:
            sizeLimit: 100Mi
```

### 2.3 Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: paiements
  namespace: cde
  labels:
    app: paiements
spec:
  type: ClusterIP
  ports:
    - name: http
      port: 8080
      targetPort: 8080
      protocol: TCP
    - name: grpc
      port: 6565
      targetPort: 6565
      protocol: TCP
  selector:
    app: paiements
```

### 2.4 HorizontalPodAutoscaler

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: paiements-hpa
  namespace: cde
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: paiements
  minReplicas: 3
  maxReplicas: 12
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
        - type: Pods
          value: 2
          periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Pods
          value: 1
          periodSeconds: 120
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
    - type: Pods
      pods:
        metric:
          name: http_server_requests_seconds_count
        target:
          type: AverageValue
          averageValue: "1000"
```

### 2.5 PodDisruptionBudget

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: paiements-pdb
  namespace: cde
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: paiements
```

### 2.6 NetworkPolicy (Cilium — CDE default deny)

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: cde-default-deny
  namespace: cde
spec:
  endpointSelector: {}
  ingress:
    - {}
  egress:
    - {}
---
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: paiements-ingress
  namespace: cde
spec:
  endpointSelector:
    matchLabels:
      app: paiements
  ingress:
    # Depuis Kong (gateway)
    - fromEndpoints:
        - matchLabels:
            app: kong
            io.kubernetes.pod.namespace: kong
      toPorts:
        - ports:
            - port: "8080"
              protocol: TCP
    # Depuis les services internes autorisés (gRPC)
    - fromEndpoints:
        - matchLabels:
            app: virements
            io.kubernetes.pod.namespace: cde
        - matchLabels:
            app: comptes
            io.kubernetes.pod.namespace: cde
      toPorts:
        - ports:
            - port: "6565"
              protocol: TCP
  egress:
    # Vers la base de données
    - toEndpoints:
        - matchLabels:
            app: paiements-db
      toPorts:
        - ports:
            - port: "5432"
              protocol: TCP
    # Vers Kafka
    - toEndpoints:
        - matchLabels:
            strimzi.io/kind: Kafka
            io.kubernetes.pod.namespace: kafka-prod
      toPorts:
        - ports:
            - port: "9093"
              protocol: TCP
    # Vers Keycloak
    - toEndpoints:
        - matchLabels:
            app: keycloak
            io.kubernetes.pod.namespace: bank-infra
      toPorts:
        - ports:
            - port: "8443"
              protocol: TCP
    # DNS
    - toEndpoints:
        - matchLabels:
            k8s:io.kubernetes.pod.namespace: kube-system
            k8s-app: kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
```

### 2.7 ResourceQuota et LimitRange (CDE)

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: cde-quota
  namespace: cde
spec:
  hard:
    requests.cpu: "32"
    requests.memory: "64Gi"
    limits.cpu: "64"
    limits.memory: "128Gi"
    pods: "100"
    services: "20"
    persistentvolumeclaims: "30"
---
apiVersion: v1
kind: LimitRange
metadata:
  name: cde-limits
  namespace: cde
spec:
  limits:
    - type: Container
      default:
        cpu: "1"
        memory: "1Gi"
      defaultRequest:
        cpu: "250m"
        memory: "512Mi"
      max:
        cpu: "4"
        memory: "4Gi"
      min:
        cpu: "100m"
        memory: "128Mi"
    - type: Pod
      max:
        cpu: "8"
        memory: "8Gi"
```

### 2.8 Pod Security Standards

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cde
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

### 2.9 OPA/Gatekeeper — Contraintes d'admission

```yaml
# Interdire les images non signées
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8sallowedregistries
spec:
  crd:
    spec:
      names:
        kind: K8sAllowedRegistries
      validation:
        openAPIV3Schema:
          type: object
          properties:
            registries:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package k8sallowedregistries
        violation[{"msg": msg}] {
          container := input.review.object.spec.containers[_]
          not startswith(container.image, input.parameters.registries[_])
          msg := sprintf("Image '%v' provient d'un registre non autorisé. Registres autorisés: %v", [container.image, input.parameters.registries])
        }
---
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sAllowedRegistries
metadata:
  name: allowed-registries
spec:
  match:
    kinds:
      - apiGroups: [""]
        kinds: ["Pod"]
    namespaces: ["cde", "bank-services"]
  parameters:
    registries:
      - "harbor.internal/bank/"
```

### 2.10 Dimensionnement des node pools (EKS)

| Node Pool | Instance Type | Nodes | Taints | Usage |
|-----------|--------------|-------|--------|-------|
| `cde` | m6i.2xlarge (8 vCPU, 32 GiB) | 3 (1/AZ) | `pci-dss=true:NoSchedule` | Services CDE (Paiements, Virements) |
| `general` | m6i.xlarge (4 vCPU, 16 GiB) | 6-12 (2-4/AZ) | — | Services non-CDE, infra |
| `kafka` | r6i.xlarge (4 vCPU, 32 GiB) | 3 (1/AZ) | `workload=kafka:NoSchedule` | Brokers Kafka |
| `monitoring` | m6i.xlarge (4 vCPU, 16 GiB) | 2 (répartis) | `workload=monitoring:PreferNoSchedule` | Prometheus, Loki, Tempo, Grafana |

---

## 3. Configuration Istio

### 3.1 Installation Istio (Helm values)

```yaml
# istio-values.yaml
global:
  meshID: bank-mesh
  network: bank-network
  proxy:
    resources:
      requests:
        cpu: 50m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 256Mi
    accessLogFile: "/dev/stdout"
    accessLogEncoding: JSON

meshConfig:
  accessLogFile: "/dev/stdout"
  accessLogEncoding: JSON
  enableTracing: true
  defaultConfig:
    tracing:
      zipkin:
        address: tempo.monitoring.svc.cluster.local:9411
      sampling: 100.0
    holdApplicationUntilProxyStarts: true
  outboundTrafficPolicy:
    mode: REGISTRY_ONLY  # Sécurité : seul le trafic vers les ServiceEntries est autorisé

pilot:
  resources:
    requests:
      cpu: 500m
      memory: 1Gi
    limits:
      cpu: 1000m
      memory: 2Gi
  autoscaleMin: 2
  autoscaleMax: 5
```

### 3.2 PeerAuthentication (mTLS STRICT)

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: cde
spec:
  mtls:
    mode: STRICT
---
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: bank-services
spec:
  mtls:
    mode: STRICT
```

### 3.3 AuthorizationPolicy — Paiements

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: paiements-policy
  namespace: cde
spec:
  selector:
    matchLabels:
      app: paiements
  action: ALLOW
  rules:
    # Kong peut appeler les endpoints REST
    - from:
        - source:
            principals: ["cluster.local/ns/kong/sa/kong-sa"]
      to:
        - operation:
            methods: ["GET", "POST", "PUT"]
            paths: ["/api/v1/paiements/*"]
    # Le service Virements peut appeler via gRPC
    - from:
        - source:
            principals: ["cluster.local/ns/cde/sa/virements-sa"]
      to:
        - operation:
            ports: ["6565"]
    # Le service Comptes peut appeler via gRPC
    - from:
        - source:
            principals: ["cluster.local/ns/cde/sa/comptes-sa"]
      to:
        - operation:
            ports: ["6565"]
    # Prometheus peut scraper les métriques
    - from:
        - source:
            principals: ["cluster.local/ns/monitoring/sa/prometheus-sa"]
      to:
        - operation:
            methods: ["GET"]
            paths: ["/actuator/prometheus"]
```

### 3.4 VirtualService et DestinationRule (canary)

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: paiements-vs
  namespace: cde
spec:
  hosts:
    - paiements.cde.svc.cluster.local
  http:
    - match:
        - headers:
            x-canary:
              exact: "true"
      route:
        - destination:
            host: paiements.cde.svc.cluster.local
            subset: canary
          weight: 100
    - route:
        - destination:
            host: paiements.cde.svc.cluster.local
            subset: stable
          weight: 100
      timeout: 10s
      retries:
        attempts: 2
        perTryTimeout: 3s
        retryOn: "5xx,reset,connect-failure"
---
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: paiements-dr
  namespace: cde
spec:
  host: paiements.cde.svc.cluster.local
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 100
      http:
        h2UpgradePolicy: UPGRADE
        maxRequestsPerConnection: 100
    outlierDetection:
      consecutive5xxErrors: 3
      interval: 10s
      baseEjectionTime: 30s
      maxEjectionPercent: 30
    tls:
      mode: ISTIO_MUTUAL
  subsets:
    - name: stable
      labels:
        version: v1
    - name: canary
      labels:
        version: v2
```

### 3.5 Strangler Fig — Routage progressif monolithe → microservice

```yaml
# Kong Route vers Istio VirtualService
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: strangler-paiements
  namespace: cde
spec:
  hosts:
    - api.bank.internal
  gateways:
    - kong-mesh-gateway
  http:
    # Routes déjà migrées → microservice
    - match:
        - uri:
            prefix: /api/v1/paiements
      route:
        - destination:
            host: paiements.cde.svc.cluster.local
            port:
              number: 8080
    # Routes non encore migrées → monolithe
    - route:
        - destination:
            host: monolithe.legacy.svc.cluster.local
            port:
              number: 8080
```

---

## 4. Configuration Kafka / Strimzi

### 4.1 Kafka Cluster (Strimzi CRD)

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: Kafka
metadata:
  name: bank-kafka
  namespace: kafka-prod
spec:
  kafka:
    version: 3.8.0
    replicas: 3
    listeners:
      - name: internal
        port: 9093
        type: internal
        tls: true
        authentication:
          type: scram-sha-512
      - name: replication
        port: 9091
        type: internal
        tls: true
    config:
      offsets.topic.replication.factor: 3
      transaction.state.log.replication.factor: 3
      transaction.state.log.min.isr: 2
      default.replication.factor: 3
      min.insync.replicas: 2
      num.partitions: 12
      log.retention.hours: 168  # 7 jours par défaut
      log.retention.bytes: -1
      auto.create.topics.enable: false
      message.max.bytes: 1048576
      compression.type: lz4
      log.message.timestamp.type: LogAppendTime
    storage:
      type: persistent-claim
      size: 500Gi
      class: gp3-encrypted
      deleteClaim: false
    resources:
      requests:
        cpu: "2"
        memory: 8Gi
      limits:
        cpu: "4"
        memory: 16Gi
    jvmOptions:
      -Xms: 4096m
      -Xmx: 4096m
    template:
      pod:
        tolerations:
          - key: "workload"
            operator: "Equal"
            value: "kafka"
            effect: "NoSchedule"
        affinity:
          podAntiAffinity:
            requiredDuringSchedulingIgnoredDuringExecution:
              - labelSelector:
                  matchExpressions:
                    - key: strimzi.io/name
                      operator: In
                      values: ["bank-kafka-kafka"]
                topologyKey: topology.kubernetes.io/zone
    metricsConfig:
      type: jmxPrometheusExporter
      valueFrom:
        configMapKeyRef:
          name: kafka-metrics
          key: kafka-metrics-config.yml
  zookeeper:
    replicas: 3
    storage:
      type: persistent-claim
      size: 50Gi
      class: gp3-encrypted
      deleteClaim: false
    resources:
      requests:
        cpu: "500m"
        memory: 2Gi
      limits:
        cpu: "1"
        memory: 4Gi
    template:
      pod:
        affinity:
          podAntiAffinity:
            requiredDuringSchedulingIgnoredDuringExecution:
              - labelSelector:
                  matchExpressions:
                    - key: strimzi.io/name
                      operator: In
                      values: ["bank-kafka-zookeeper"]
                topologyKey: topology.kubernetes.io/zone
  entityOperator:
    topicOperator:
      resources:
        requests:
          cpu: 100m
          memory: 256Mi
    userOperator:
      resources:
        requests:
          cpu: 100m
          memory: 256Mi
```

### 4.2 Topics Kafka (CRD)

```yaml
# Topics métier
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: paiements.transaction.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: paiements
spec:
  partitions: 12
  replicas: 3
  config:
    retention.ms: "604800000"     # 7 jours
    min.insync.replicas: "2"
    cleanup.policy: "delete"
    compression.type: "lz4"
    max.message.bytes: "1048576"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: paiements.cdc.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: paiements
spec:
  partitions: 6
  replicas: 3
  config:
    retention.ms: "604800000"
    min.insync.replicas: "2"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: comptes.solde.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: comptes
spec:
  partitions: 12
  replicas: 3
  config:
    retention.ms: "604800000"
    min.insync.replicas: "2"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: virements.ordre.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: virements
spec:
  partitions: 12
  replicas: 3
  config:
    retention.ms: "604800000"
    min.insync.replicas: "2"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: audit.trail.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: audit
spec:
  partitions: 6
  replicas: 3
  config:
    retention.ms: "7776000000"    # 90 jours (PCI-DSS)
    min.insync.replicas: "2"
    cleanup.policy: "delete"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: kyc.verification.events
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: kyc
spec:
  partitions: 6
  replicas: 3
  config:
    retention.ms: "604800000"
    min.insync.replicas: "2"
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: notification.send.commands
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-kafka
    domain: notification
spec:
  partitions: 6
  replicas: 3
  config:
    retention.ms: "259200000"     # 3 jours
    min.insync.replicas: "2"
```

### 4.3 Schémas Avro (exemples)

```json
// paiement-transaction-event.avsc
{
  "type": "record",
  "name": "PaiementTransactionEvent",
  "namespace": "com.bank.paiements.events",
  "doc": "Événement métier émis lors d'une transaction de paiement",
  "fields": [
    {"name": "eventId", "type": "string", "doc": "UUID unique de l'événement"},
    {"name": "eventType", "type": {"type": "enum", "name": "PaiementEventType",
      "symbols": ["PAIEMENT_INITIE", "PAIEMENT_AUTORISE", "PAIEMENT_REFUSE", "PAIEMENT_EXECUTE", "PAIEMENT_ANNULE"]
    }},
    {"name": "timestamp", "type": "long", "logicalType": "timestamp-millis"},
    {"name": "paiementId", "type": "string"},
    {"name": "compteId", "type": "string"},
    {"name": "montant", "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 2}},
    {"name": "devise", "type": "string", "default": "EUR"},
    {"name": "typePaiement", "type": "string"},
    {"name": "statut", "type": "string"},
    {"name": "correlationId", "type": "string", "doc": "ID de corrélation pour le tracing distribué"},
    {"name": "metadata", "type": ["null", {"type": "map", "values": "string"}], "default": null}
  ]
}
```

### 4.4 Debezium Connector (Kafka Connect — phase transitoire)

```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaConnect
metadata:
  name: bank-connect
  namespace: kafka-prod
  annotations:
    strimzi.io/use-connector-resources: "true"
spec:
  version: 3.8.0
  replicas: 2
  bootstrapServers: bank-kafka-kafka-bootstrap:9093
  tls:
    trustedCertificates:
      - secretName: bank-kafka-cluster-ca-cert
        certificate: ca.crt
  authentication:
    type: scram-sha-512
    username: kafka-connect
    passwordSecret:
      secretName: kafka-connect-credentials
      password: password
  config:
    group.id: bank-connect-cluster
    offset.storage.topic: connect-offsets
    config.storage.topic: connect-configs
    status.storage.topic: connect-status
    offset.storage.replication.factor: 3
    config.storage.replication.factor: 3
    status.storage.replication.factor: 3
    key.converter: org.apache.kafka.connect.json.JsonConverter
    value.converter: io.confluent.connect.avro.AvroConverter
    value.converter.schema.registry.url: http://schema-registry:8081
  build:
    output:
      type: docker
      image: harbor.internal/bank/kafka-connect:latest
      pushSecret: harbor-push-secret
    plugins:
      - name: debezium-postgres
        artifacts:
          - type: maven
            group: io.debezium
            artifact: debezium-connector-postgres
            version: 2.7.3.Final
      - name: debezium-transforms
        artifacts:
          - type: maven
            group: io.debezium
            artifact: debezium-scripting
            version: 2.7.3.Final
  resources:
    requests:
      cpu: 500m
      memory: 1Gi
    limits:
      cpu: 1
      memory: 2Gi
---
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaConnector
metadata:
  name: monolith-cdc-connector
  namespace: kafka-prod
  labels:
    strimzi.io/cluster: bank-connect
spec:
  class: io.debezium.connector.postgresql.PostgresConnector
  tasksMax: 1
  config:
    database.hostname: monolith-db.legacy.svc.cluster.local
    database.port: 5432
    database.user: ${file:/vault/secrets/db-creds:username}
    database.password: ${file:/vault/secrets/db-creds:password}
    database.dbname: bankdb
    plugin.name: pgoutput
    slot.name: debezium_migration
    publication.name: dbz_publication
    topic.prefix: legacy
    table.include.list: >-
      public.account,public.payment,public.transfer,
      public.customer,public.kyc_document
    column.exclude.list: >-
      public.account.ssn,public.account.tax_id,
      public.payment.card_number,public.payment.cvv
    transforms: route,unwrap
    transforms.route.type: io.debezium.transforms.ByLogicalTableRouter
    transforms.route.topic.regex: "legacy\\.(.*)"
    transforms.route.topic.replacement: "$1.cdc.events"
    transforms.unwrap.type: io.debezium.transforms.ExtractNewRecordState
    transforms.unwrap.drop.tombstones: false
    transforms.unwrap.delete.handling.mode: rewrite
    snapshot.mode: initial
    heartbeat.interval.ms: 10000
    tombstones.on.delete: true
    signal.data.collection: public.debezium_signal
    errors.tolerance: all
    errors.deadletterqueue.topic.name: cdc.dead-letter
    errors.deadletterqueue.topic.replication.factor: 3
    errors.deadletterqueue.context.headers.enable: true
```

---

## 5. Configuration Keycloak

### 5.1 Déploiement Keycloak (Helm values)

```yaml
# keycloak-values.yaml (Bitnami Helm chart)
auth:
  adminUser: admin
  existingSecret: keycloak-admin-secret

replicaCount: 3
production: true

postgresql:
  enabled: false
externalDatabase:
  host: keycloak-db.bank-infra.svc.cluster.local
  port: 5432
  database: keycloak
  existingSecret: keycloak-db-secret

ingress:
  enabled: false  # Exposé via Kong

resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: 2
    memory: 2Gi

extraEnvVars:
  - name: KC_FEATURES
    value: "token-exchange,admin-fine-grained-authz"
  - name: KC_METRICS_ENABLED
    value: "true"
  - name: KC_HEALTH_ENABLED
    value: "true"
  - name: KC_HOSTNAME_STRICT
    value: "true"
  - name: KC_HOSTNAME
    value: "auth.bank.example.com"
  - name: KC_PROXY_HEADERS
    value: "xforwarded"
```

### 5.2 Realm `bank` (export JSON partiel)

```json
{
  "realm": "bank",
  "enabled": true,
  "sslRequired": "all",
  "registrationAllowed": false,
  "bruteForceProtected": true,
  "permanentLockout": false,
  "maxFailureWaitSeconds": 900,
  "failureFactor": 5,
  "waitIncrementSeconds": 60,
  "accessTokenLifespan": 300,
  "accessTokenLifespanForImplicitFlow": 900,
  "ssoSessionIdleTimeout": 1800,
  "ssoSessionMaxLifespan": 36000,
  "offlineSessionIdleTimeout": 2592000,
  "accessCodeLifespan": 60,
  "passwordPolicy": "length(12) and upperCase(1) and lowerCase(1) and digits(1) and specialChars(1) and notUsername and passwordHistory(12)",
  "otpPolicyType": "totp",
  "otpPolicyAlgorithm": "HmacSHA256",
  "otpPolicyDigits": 6,
  "otpPolicyPeriod": 30,
  "roles": {
    "realm": [
      {"name": "bank_admin", "description": "Administrateur bancaire"},
      {"name": "bank_operator", "description": "Opérateur bancaire"},
      {"name": "bank_auditor", "description": "Auditeur (lecture seule)"},
      {"name": "customer", "description": "Client de la banque"}
    ]
  },
  "clients": [
    {
      "clientId": "bank-portal",
      "name": "Portail bancaire",
      "enabled": true,
      "publicClient": true,
      "standardFlowEnabled": true,
      "directAccessGrantsEnabled": false,
      "protocol": "openid-connect",
      "redirectUris": ["https://portal.bank.example.com/*"],
      "webOrigins": ["https://portal.bank.example.com"],
      "attributes": {
        "pkce.code.challenge.method": "S256",
        "post.logout.redirect.uris": "https://portal.bank.example.com"
      }
    },
    {
      "clientId": "paiements-service",
      "name": "Microservice Paiements",
      "enabled": true,
      "bearerOnly": true,
      "protocol": "openid-connect",
      "authorizationServicesEnabled": true,
      "authorizationSettings": {
        "policyEnforcementMode": "ENFORCING",
        "resources": [
          {
            "name": "paiement-resource",
            "uris": ["/api/v1/paiements/*"],
            "scopes": [
              {"name": "paiement:read"},
              {"name": "paiement:create"},
              {"name": "paiement:cancel"}
            ]
          }
        ],
        "policies": [
          {
            "name": "admin-policy",
            "type": "role",
            "config": {
              "roles": "[{\"id\":\"bank_admin\",\"required\":true}]"
            }
          },
          {
            "name": "customer-read-policy",
            "type": "role",
            "config": {
              "roles": "[{\"id\":\"customer\",\"required\":true}]"
            }
          }
        ],
        "permissions": [
          {
            "name": "paiement-read-permission",
            "type": "scope",
            "resources": ["paiement-resource"],
            "scopes": ["paiement:read"],
            "policies": ["customer-read-policy", "admin-policy"],
            "decisionStrategy": "AFFIRMATIVE"
          },
          {
            "name": "paiement-create-permission",
            "type": "scope",
            "resources": ["paiement-resource"],
            "scopes": ["paiement:create"],
            "policies": ["admin-policy"],
            "decisionStrategy": "UNANIMOUS"
          }
        ]
      }
    },
    {
      "clientId": "dsp2-api",
      "name": "API DSP2/Open Banking",
      "enabled": true,
      "publicClient": false,
      "serviceAccountsEnabled": true,
      "protocol": "openid-connect",
      "standardFlowEnabled": true,
      "attributes": {
        "pkce.code.challenge.method": "S256"
      },
      "redirectUris": ["https://tpp.partner.com/callback"],
      "defaultClientScopes": ["openid", "profile", "accounts", "payments"]
    }
  ],
  "clientScopes": [
    {
      "name": "accounts",
      "protocol": "openid-connect",
      "attributes": {"include.in.token.scope": "true"},
      "protocolMappers": [
        {
          "name": "accounts-audience",
          "protocol": "openid-connect",
          "protocolMapper": "oidc-audience-mapper",
          "config": {
            "included.client.audience": "comptes-service",
            "id.token.claim": "false",
            "access.token.claim": "true"
          }
        }
      ]
    },
    {
      "name": "payments",
      "protocol": "openid-connect",
      "attributes": {"include.in.token.scope": "true"}
    }
  ],
  "components": {
    "org.keycloak.storage.UserStorageProvider": [
      {
        "name": "ldap-federation",
        "providerId": "ldap",
        "config": {
          "vendor": ["ad"],
          "connectionUrl": ["ldaps://ldap.bank.internal:636"],
          "bindDn": ["cn=svc-keycloak,ou=services,dc=bank,dc=internal"],
          "usersDn": ["ou=users,dc=bank,dc=internal"],
          "userObjectClasses": ["person"],
          "editMode": ["READ_ONLY"],
          "syncRegistrations": ["false"],
          "importEnabled": ["true"],
          "batchSizeForSync": ["1000"],
          "fullSyncPeriod": ["604800"],
          "changedSyncPeriod": ["86400"]
        }
      }
    ]
  }
}
```

---

## 6. Configuration Vault

### 6.1 Déploiement Vault (Helm values)

```yaml
# vault-values.yaml
server:
  ha:
    enabled: true
    replicas: 3
    raft:
      enabled: true
      config: |
        ui = true
        listener "tcp" {
          tls_disable = 0
          address = "[::]:8200"
          cluster_address = "[::]:8201"
          tls_cert_file = "/vault/userconfig/tls/tls.crt"
          tls_key_file  = "/vault/userconfig/tls/tls.key"
          tls_client_ca_file = "/vault/userconfig/tls/ca.crt"
        }
        storage "raft" {
          path = "/vault/data"
          retry_join {
            leader_api_addr = "https://vault-0.vault-internal:8200"
            leader_ca_cert_file = "/vault/userconfig/tls/ca.crt"
          }
          retry_join {
            leader_api_addr = "https://vault-1.vault-internal:8200"
            leader_ca_cert_file = "/vault/userconfig/tls/ca.crt"
          }
          retry_join {
            leader_api_addr = "https://vault-2.vault-internal:8200"
            leader_ca_cert_file = "/vault/userconfig/tls/ca.crt"
          }
        }
        telemetry {
          prometheus_retention_time = "24h"
          disable_hostname = true
        }
        seal "awskms" {
          region     = "eu-west-1"
          kms_key_id = "alias/vault-auto-unseal"
        }
  resources:
    requests:
      cpu: 500m
      memory: 1Gi
    limits:
      cpu: 2
      memory: 2Gi
  dataStorage:
    enabled: true
    size: 50Gi
    storageClass: gp3-encrypted
  auditStorage:
    enabled: true
    size: 50Gi
    storageClass: gp3-encrypted

injector:
  enabled: true
  resources:
    requests:
      cpu: 100m
      memory: 128Mi
```

### 6.2 Configuration Vault (scripts Terraform/CLI)

```bash
#!/bin/bash
# vault-configure.sh — Script d'initialisation Vault post-déploiement

export VAULT_ADDR="https://vault.bank-infra.svc.cluster.local:8200"

# --- 1. Activer le moteur de secrets database (PostgreSQL) ---
vault secrets enable -path=database database

# Configuration pour le service Paiements
vault write database/config/paiements-db \
  plugin_name="postgresql-database-plugin" \
  allowed_roles="paiements-role" \
  connection_url="postgresql://{{username}}:{{password}}@paiements-db.cde.svc.cluster.local:5432/paiements_db?sslmode=require" \
  username="vault_admin" \
  password="INITIAL_PASSWORD" \
  password_authentication="scram-sha-256"

# Rôle dynamique : credentials éphémères TTL 1h, max 24h
vault write database/roles/paiements-role \
  db_name="paiements-db" \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; \
    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO \"{{name}}\"; \
    GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO \"{{name}}\";" \
  revocation_statements="REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM \"{{name}}\"; DROP ROLE IF EXISTS \"{{name}}\";" \
  default_ttl="1h" \
  max_ttl="24h"

# Répéter pour chaque service...
# vault write database/config/comptes-db ...
# vault write database/config/virements-db ...

# --- 2. Activer le moteur Transit (chiffrement PCI-DSS) ---
vault secrets enable -path=transit transit

# Clé de chiffrement pour les données cartes (PCI-DSS Req. 3)
vault write -f transit/keys/card-data-key \
  type="aes256-gcm96" \
  auto_rotate_period="90d" \
  min_decryption_version=1 \
  min_encryption_version=0 \
  deletion_allowed=false

# Clé pour les données PII (RGPD)
vault write -f transit/keys/pii-encryption-key \
  type="aes256-gcm96" \
  auto_rotate_period="180d"

# --- 3. Activer l'authentification Kubernetes ---
vault auth enable kubernetes

vault write auth/kubernetes/config \
  kubernetes_host="https://kubernetes.default.svc.cluster.local:443" \
  kubernetes_ca_cert=@/var/run/secrets/kubernetes.io/serviceaccount/ca.crt

# Rôle pour le service Paiements
vault write auth/kubernetes/role/paiements \
  bound_service_account_names="paiements-sa" \
  bound_service_account_namespaces="cde" \
  policies="paiements-policy" \
  ttl="1h"

# Rôle pour le service Comptes
vault write auth/kubernetes/role/comptes \
  bound_service_account_names="comptes-sa" \
  bound_service_account_namespaces="cde" \
  policies="comptes-policy" \
  ttl="1h"

# --- 4. Activer le moteur PKI ---
vault secrets enable -path=pki pki
vault secrets tune -max-lease-ttl=87600h pki

vault write pki/root/generate/internal \
  common_name="Bank Internal CA" \
  ttl="87600h"

vault write pki/config/urls \
  issuing_certificates="https://vault.bank-infra.svc.cluster.local:8200/v1/pki/ca" \
  crl_distribution_points="https://vault.bank-infra.svc.cluster.local:8200/v1/pki/crl"

# --- 5. Activer l'audit ---
vault audit enable file file_path=/vault/audit/audit.log
vault audit enable syslog tag="vault" facility="AUTH"
```

### 6.3 Politiques Vault (HCL)

```hcl
# paiements-policy.hcl
path "database/creds/paiements-role" {
  capabilities = ["read"]
}

path "transit/encrypt/card-data-key" {
  capabilities = ["update"]
}

path "transit/decrypt/card-data-key" {
  capabilities = ["update"]
}

path "transit/encrypt/pii-encryption-key" {
  capabilities = ["update"]
}

path "transit/decrypt/pii-encryption-key" {
  capabilities = ["update"]
}

path "secret/data/paiements/*" {
  capabilities = ["read"]
}

# Interdire l'accès aux secrets des autres services
path "database/creds/comptes-role" {
  capabilities = ["deny"]
}
path "database/creds/virements-role" {
  capabilities = ["deny"]
}
```

---

## 7. Configuration CI/CD

### 7.1 GitLab CI Pipeline (`.gitlab-ci.yml`)

```yaml
# .gitlab-ci.yml — Pipeline type pour un microservice bancaire
stages:
  - validate
  - build
  - test
  - security
  - package
  - deploy

variables:
  MAVEN_OPTS: "-Dmaven.repo.local=.m2/repository"
  HARBOR_REGISTRY: harbor.internal/bank
  IMAGE_NAME: ${HARBOR_REGISTRY}/${CI_PROJECT_NAME}
  IMAGE_TAG: ${CI_COMMIT_SHORT_SHA}

cache:
  key: "${CI_PROJECT_NAME}-${CI_COMMIT_REF_SLUG}"
  paths:
    - .m2/repository

# --- VALIDATE ---
lint:
  stage: validate
  image: eclipse-temurin:21-jdk-alpine
  script:
    - ./mvnw -B checkstyle:check spotbugs:check
  rules:
    - if: $CI_MERGE_REQUEST_ID

# --- BUILD ---
compile:
  stage: build
  image: eclipse-temurin:21-jdk-alpine
  script:
    - ./mvnw -B compile
  artifacts:
    paths:
      - "**/target/"
    expire_in: 1 hour

# --- TEST ---
unit-tests:
  stage: test
  image: eclipse-temurin:21-jdk-alpine
  services:
    - name: postgres:16-alpine
      alias: test-db
      variables:
        POSTGRES_DB: testdb
        POSTGRES_USER: test
        POSTGRES_PASSWORD: test
  variables:
    DB_HOST: test-db
    DB_NAME: testdb
    DB_USERNAME: test
    DB_PASSWORD: test
  script:
    - ./mvnw -B verify -Punit-tests
  artifacts:
    reports:
      junit: "**/target/surefire-reports/TEST-*.xml"
      coverage_report:
        coverage_format: cobertura
        path: "**/target/site/jacoco/jacoco.xml"
  coverage: '/Total.*?([0-9]{1,3})%/'

integration-tests:
  stage: test
  image: eclipse-temurin:21-jdk-alpine
  services:
    - name: postgres:16-alpine
      alias: test-db
    - name: confluentinc/cp-kafka:7.7.1
      alias: test-kafka
  script:
    - ./mvnw -B verify -Pintegration-tests
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_MERGE_REQUEST_ID

contract-tests:
  stage: test
  image: eclipse-temurin:21-jdk-alpine
  script:
    - ./mvnw -B verify -Pcontract-tests
  rules:
    - if: $CI_MERGE_REQUEST_ID

# --- SECURITY ---
sast:
  stage: security
  image: semgrep/semgrep:latest
  script:
    - semgrep scan --config=auto --config=p/java --config=p/owasp-top-ten
      --json --output=semgrep-results.json .
  artifacts:
    reports:
      sast: semgrep-results.json
  allow_failure: false

dependency-check:
  stage: security
  image: eclipse-temurin:21-jdk-alpine
  script:
    - ./mvnw -B org.owasp:dependency-check-maven:check
      -DfailBuildOnCVSS=7
      -DsuppressionFile=.owasp-suppressions.xml
  artifacts:
    paths:
      - "**/target/dependency-check-report.html"

# --- PACKAGE ---
build-image:
  stage: package
  image: docker:27
  services:
    - docker:27-dind
  script:
    # Build
    - docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .
    - docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${IMAGE_NAME}:latest

    # Scan Trivy
    - docker run --rm
      -v /var/run/docker.sock:/var/run/docker.sock
      aquasec/trivy:latest image
      --severity HIGH,CRITICAL
      --exit-code 1
      --ignore-unfixed
      --format json
      --output trivy-results.json
      ${IMAGE_NAME}:${IMAGE_TAG}

    # Sign avec Cosign
    - cosign sign --key env://COSIGN_PRIVATE_KEY ${IMAGE_NAME}:${IMAGE_TAG}

    # SBOM
    - syft ${IMAGE_NAME}:${IMAGE_TAG} -o spdx-json > sbom.spdx.json

    # Push vers Harbor
    - docker push ${IMAGE_NAME}:${IMAGE_TAG}
    - docker push ${IMAGE_NAME}:latest

    # Attacher le SBOM à l'image
    - cosign attach sbom --sbom sbom.spdx.json ${IMAGE_NAME}:${IMAGE_TAG}
  artifacts:
    paths:
      - trivy-results.json
      - sbom.spdx.json
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

# --- DEPLOY (GitOps) ---
update-manifests:
  stage: deploy
  image: alpine/git:latest
  script:
    - git clone https://${GITLAB_TOKEN}@gitlab.internal/bank/k8s-manifests.git
    - cd k8s-manifests
    - |
      yq eval ".spec.template.spec.containers[0].image = \"${IMAGE_NAME}:${IMAGE_TAG}\"" \
        -i environments/prod/services/${CI_PROJECT_NAME}/deployment.yaml
    - git add .
    - git commit -m "chore: update ${CI_PROJECT_NAME} to ${IMAGE_TAG}"
    - git push
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

### 7.2 ArgoCD ApplicationSet

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: bank-services
  namespace: argocd
spec:
  generators:
    - git:
        repoURL: https://gitlab.internal/bank/k8s-manifests.git
        revision: main
        directories:
          - path: "environments/prod/services/*"
  template:
    metadata:
      name: "{{path.basename}}"
      labels:
        app.kubernetes.io/part-of: bank-platform
    spec:
      project: bank-prod
      source:
        repoURL: https://gitlab.internal/bank/k8s-manifests.git
        targetRevision: main
        path: "{{path}}"
      destination:
        server: https://kubernetes.default.svc
        namespace: "{{path.basename}}"
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
          allowEmpty: false
        syncOptions:
          - CreateNamespace=false
          - PrunePropagationPolicy=foreground
          - PruneLast=true
          - ApplyOutOfSyncOnly=true
        retry:
          limit: 3
          backoff:
            duration: 5s
            factor: 2
            maxDuration: 3m
      ignoreDifferences:
        - group: apps
          kind: Deployment
          jsonPointers:
            - /spec/replicas  # Géré par HPA
---
# ArgoCD Project avec restrictions
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: bank-prod
  namespace: argocd
spec:
  description: "Projet bancaire production"
  sourceRepos:
    - "https://gitlab.internal/bank/*"
  destinations:
    - namespace: "cde"
      server: https://kubernetes.default.svc
    - namespace: "bank-services"
      server: https://kubernetes.default.svc
    - namespace: "bank-infra"
      server: https://kubernetes.default.svc
  clusterResourceWhitelist:
    - group: ""
      kind: Namespace
  namespaceResourceBlacklist:
    - group: ""
      kind: Secret  # Les secrets sont gérés par Vault, pas par ArgoCD
  roles:
    - name: deployer
      description: "Rôle de déploiement CI/CD"
      policies:
        - p, proj:bank-prod:deployer, applications, sync, bank-prod/*, allow
        - p, proj:bank-prod:deployer, applications, get, bank-prod/*, allow
      groups:
        - bank-deployers
```

### 7.3 Structure du repo Git manifests

```
k8s-manifests/
├── environments/
│   ├── prod/
│   │   ├── services/
│   │   │   ├── paiements/
│   │   │   │   ├── deployment.yaml
│   │   │   │   ├── service.yaml
│   │   │   │   ├── hpa.yaml
│   │   │   │   ├── pdb.yaml
│   │   │   │   ├── network-policy.yaml
│   │   │   │   └── kustomization.yaml
│   │   │   ├── comptes/
│   │   │   ├── virements/
│   │   │   ├── credits/
│   │   │   ├── kyc/
│   │   │   ├── reporting/
│   │   │   ├── notification/
│   │   │   ├── audit/
│   │   │   └── referentiel-client/
│   │   └── infra/
│   │       ├── kafka/
│   │       ├── keycloak/
│   │       ├── kong/
│   │       ├── istio/
│   │       ├── vault/
│   │       └── monitoring/
│   ├── preprod/
│   ├── staging/
│   └── dev/
└── base/
    ├── service-template/
    │   ├── deployment.yaml
    │   ├── service.yaml
    │   ├── hpa.yaml
    │   └── kustomization.yaml
    └── kustomization.yaml
```

---

## 8. Configuration PostgreSQL

### 8.1 CloudNativePG Cluster (opérateur K8s)

```yaml
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: paiements-db
  namespace: cde
spec:
  instances: 3
  imageName: ghcr.io/cloudnative-pg/postgresql:16.4
  primaryUpdateStrategy: unsupervised

  postgresql:
    parameters:
      max_connections: "200"
      shared_buffers: "2GB"
      effective_cache_size: "6GB"
      work_mem: "16MB"
      maintenance_work_mem: "512MB"
      random_page_cost: "1.1"
      effective_io_concurrency: "200"
      wal_buffers: "64MB"
      min_wal_size: "1GB"
      max_wal_size: "4GB"
      max_worker_processes: "8"
      max_parallel_workers_per_gather: "4"
      max_parallel_workers: "8"
      log_statement: "mod"
      log_min_duration_statement: "500"
      log_checkpoints: "on"
      log_connections: "on"
      log_disconnections: "on"
      log_lock_waits: "on"
      log_temp_files: "0"
      ssl: "on"
      password_encryption: "scram-sha-256"
    pg_hba:
      - "hostssl all all 0.0.0.0/0 scram-sha-256"

  bootstrap:
    initdb:
      database: paiements_db
      owner: app_owner
      postInitApplicationSQL:
        - CREATE EXTENSION IF NOT EXISTS pgcrypto;
        - CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
        - CREATE EXTENSION IF NOT EXISTS pgaudit;

  storage:
    size: 100Gi
    storageClass: gp3-encrypted
  walStorage:
    size: 30Gi
    storageClass: gp3-encrypted

  resources:
    requests:
      cpu: "1"
      memory: "4Gi"
    limits:
      cpu: "4"
      memory: "8Gi"

  affinity:
    topologyKey: topology.kubernetes.io/zone
    nodeSelector:
      node-pool: cde
    tolerations:
      - key: "pci-dss"
        operator: "Equal"
        value: "true"
        effect: "NoSchedule"

  backup:
    barmanObjectStore:
      destinationPath: "s3://bank-db-backups/paiements/"
      s3Credentials:
        accessKeyId:
          name: s3-backup-creds
          key: ACCESS_KEY_ID
        secretAccessKey:
          name: s3-backup-creds
          key: SECRET_ACCESS_KEY
      wal:
        compression: gzip
      data:
        compression: gzip
    retentionPolicy: "90d"

  monitoring:
    enablePodMonitor: true
```

### 8.2 PgBouncer (connection pooling)

```yaml
apiVersion: postgresql.cnpg.io/v1
kind: Pooler
metadata:
  name: paiements-db-pgbouncer
  namespace: cde
spec:
  cluster:
    name: paiements-db
  instances: 2
  type: rw
  pgbouncer:
    poolMode: transaction
    parameters:
      max_client_conn: "500"
      default_pool_size: "25"
      min_pool_size: "5"
      reserve_pool_size: "5"
      reserve_pool_timeout: "3"
      server_reset_query: "DISCARD ALL"
      server_check_query: "SELECT 1"
      server_check_delay: "30"
      log_connections: "1"
      log_disconnections: "1"
      stats_period: "60"
      client_tls_sslmode: "require"
  template:
    metadata:
      labels:
        app: paiements-db-pgbouncer
    spec:
      containers:
        - name: pgbouncer
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi
```

### 8.3 Flyway Migrations (service Paiements)

```sql
-- V001__create_payment_schema.sql
CREATE SCHEMA IF NOT EXISTS paiements;
SET search_path TO paiements;

-- Table principale (partitionnée)
CREATE TABLE payment (
    id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    account_id      UUID NOT NULL,
    amount          NUMERIC(18,2) NOT NULL CHECK (amount > 0),
    currency        CHAR(3) NOT NULL DEFAULT 'EUR',
    type            VARCHAR(20) NOT NULL CHECK (type IN ('CB', 'PRELEVEMENT', 'CHEQUE', 'VIREMENT_INTERNE')),
    status          VARCHAR(20) NOT NULL DEFAULT 'PENDING'
                    CHECK (status IN ('PENDING','AUTHORIZED','PROCESSING','EXECUTED','FAILED','CANCELLED','REVERSED')),
    direction       VARCHAR(10) NOT NULL CHECK (direction IN ('DEBIT', 'CREDIT')),
    reference       VARCHAR(35) UNIQUE NOT NULL,
    idempotency_key UUID UNIQUE NOT NULL,
    description     VARCHAR(140),
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    executed_at     TIMESTAMPTZ,
    created_by      VARCHAR(100) NOT NULL
) PARTITION BY RANGE (created_at);

-- Partition initiale
CREATE TABLE payment_2026_q1 PARTITION OF payment
    FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');
CREATE TABLE payment_2026_q2 PARTITION OF payment
    FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');

-- Index
CREATE INDEX idx_payment_account_date ON payment (account_id, created_at DESC);
CREATE INDEX idx_payment_status ON payment (status) WHERE status IN ('PENDING', 'PROCESSING', 'AUTHORIZED');
CREATE INDEX idx_payment_reference ON payment (reference);
CREATE INDEX idx_payment_created_at ON payment (created_at DESC);

-- Table Outbox pour CDC
CREATE TABLE payment_outbox (
    id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    aggregate_type  VARCHAR(50) NOT NULL DEFAULT 'Payment',
    aggregate_id    UUID NOT NULL,
    event_type      VARCHAR(100) NOT NULL,
    payload         JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    published       BOOLEAN DEFAULT FALSE
);
CREATE INDEX idx_outbox_unpublished ON payment_outbox (created_at) WHERE published = FALSE;

-- Trigger updated_at
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_payment_updated
    BEFORE UPDATE ON payment
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- pgAudit pour PCI-DSS Req. 10
ALTER SYSTEM SET pgaudit.log = 'write, ddl, role';
ALTER SYSTEM SET pgaudit.log_catalog = 'off';
SELECT pg_reload_conf();
```

```sql
-- V002__create_indexes_and_views.sql
SET search_path TO paiements;

-- Vue matérialisée pour le dashboard opérationnel
CREATE MATERIALIZED VIEW payment_daily_stats AS
SELECT
    date_trunc('day', created_at) AS jour,
    type,
    status,
    COUNT(*) AS nb_transactions,
    SUM(amount) AS montant_total,
    AVG(amount) AS montant_moyen
FROM payment
WHERE created_at > now() - INTERVAL '90 days'
GROUP BY 1, 2, 3
WITH DATA;

CREATE UNIQUE INDEX idx_payment_daily_stats ON payment_daily_stats (jour, type, status);

-- Rafraîchissement programmé via pg_cron ou job K8s
```

---

## 9. Configuration Observabilité

### 9.1 Prometheus ServiceMonitor

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: paiements-monitor
  namespace: monitoring
  labels:
    release: prometheus
spec:
  namespaceSelector:
    matchNames:
      - cde
  selector:
    matchLabels:
      app: paiements
  endpoints:
    - port: http
      path: /actuator/prometheus
      interval: 15s
      scrapeTimeout: 10s
      honorLabels: true
      metricRelabelings:
        - sourceLabels: [__name__]
          regex: "jvm_.*|http_server_.*|spring_kafka_.*|db_.*|resilience4j_.*"
          action: keep
---
# ServiceMonitor pour Kafka (Strimzi)
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: kafka-monitor
  namespace: monitoring
  labels:
    release: prometheus
spec:
  namespaceSelector:
    matchNames:
      - kafka-prod
  selector:
    matchLabels:
      strimzi.io/kind: Kafka
  endpoints:
    - port: tcp-prometheus
      path: /metrics
      interval: 15s
```

### 9.2 Alerting Rules (PrometheusRule)

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: bank-services-alerts
  namespace: monitoring
  labels:
    release: prometheus
spec:
  groups:
    - name: paiements.rules
      rules:
        # Taux d'erreur HTTP > 1%
        - alert: PaiementsHighErrorRate
          expr: |
            (
              sum(rate(http_server_requests_seconds_count{namespace="cde",app="paiements",status=~"5.."}[5m]))
              /
              sum(rate(http_server_requests_seconds_count{namespace="cde",app="paiements"}[5m]))
            ) > 0.01
          for: 2m
          labels:
            severity: critical
            team: paiements
            pci_dss: "true"
          annotations:
            summary: "Taux d'erreur élevé sur le service Paiements ({{ $value | humanizePercentage }})"
            runbook_url: "https://wiki.bank.internal/runbooks/paiements-high-error-rate"

        # Latence P99 > 3s
        - alert: PaiementsHighLatency
          expr: |
            histogram_quantile(0.99, sum(rate(http_server_requests_seconds_bucket{namespace="cde",app="paiements"}[5m])) by (le))
            > 3
          for: 5m
          labels:
            severity: warning
            team: paiements
          annotations:
            summary: "Latence P99 élevée sur Paiements ({{ $value | humanizeDuration }})"

        # Circuit breaker ouvert
        - alert: CircuitBreakerOpen
          expr: resilience4j_circuitbreaker_state{namespace="cde", state="open"} == 1
          for: 1m
          labels:
            severity: critical
            team: platform
          annotations:
            summary: "Circuit breaker ouvert: {{ $labels.name }} dans {{ $labels.app }}"

    - name: kafka.rules
      rules:
        # Consumer lag > 10000
        - alert: KafkaConsumerLagHigh
          expr: kafka_consumergroup_lag_sum > 10000
          for: 5m
          labels:
            severity: warning
            team: platform
          annotations:
            summary: "Consumer lag élevé: {{ $labels.consumergroup }} sur {{ $labels.topic }}"

        # Sous-réplication
        - alert: KafkaUnderReplicatedPartitions
          expr: kafka_server_replicamanager_underreplicatedpartitions > 0
          for: 5m
          labels:
            severity: critical
            team: platform
          annotations:
            summary: "Partitions sous-répliquées sur le cluster Kafka"

    - name: database.rules
      rules:
        # Connexions DB > 80%
        - alert: PostgreSQLConnectionsHigh
          expr: |
            sum by (datname) (pg_stat_activity_count)
            / on (datname) pg_settings_max_connections
            > 0.8
          for: 5m
          labels:
            severity: warning
            team: dba
          annotations:
            summary: "Connexions PostgreSQL élevées: {{ $labels.datname }}"

        # Replication lag Debezium
        - alert: DebeziumReplicationLagHigh
          expr: debezium_metrics_streaming_milliseconds_since_last_event > 60000
          for: 5m
          labels:
            severity: critical
            team: platform
          annotations:
            summary: "Debezium replication lag > 60s"

    - name: sla.rules
      rules:
        # SLA 99.99% — plus de 5 minutes de downtime sur 30 jours
        - alert: SLABudgetBurning
          expr: |
            1 - (
              sum(rate(http_server_requests_seconds_count{namespace=~"cde|bank-services",status!~"5.."}[30d]))
              /
              sum(rate(http_server_requests_seconds_count{namespace=~"cde|bank-services"}[30d]))
            ) > 0.0001
          for: 10m
          labels:
            severity: critical
            team: sre
          annotations:
            summary: "Budget d'erreur SLA 99.99% en cours de consommation"
```

### 9.3 Grafana Dashboard (JSON provisioning — extrait)

```json
{
  "dashboard": {
    "title": "Paiements Service - Overview",
    "uid": "paiements-overview",
    "tags": ["bank", "paiements", "cde"],
    "panels": [
      {
        "title": "Taux de requêtes (req/s)",
        "type": "timeseries",
        "targets": [
          {
            "expr": "sum(rate(http_server_requests_seconds_count{namespace=\"cde\",app=\"paiements\"}[5m]))",
            "legendFormat": "Total"
          },
          {
            "expr": "sum(rate(http_server_requests_seconds_count{namespace=\"cde\",app=\"paiements\",status=~\"2..\"}[5m]))",
            "legendFormat": "2xx"
          },
          {
            "expr": "sum(rate(http_server_requests_seconds_count{namespace=\"cde\",app=\"paiements\",status=~\"5..\"}[5m]))",
            "legendFormat": "5xx"
          }
        ]
      },
      {
        "title": "Latence (P50 / P95 / P99)",
        "type": "timeseries",
        "targets": [
          {
            "expr": "histogram_quantile(0.50, sum(rate(http_server_requests_seconds_bucket{namespace=\"cde\",app=\"paiements\"}[5m])) by (le))",
            "legendFormat": "P50"
          },
          {
            "expr": "histogram_quantile(0.95, sum(rate(http_server_requests_seconds_bucket{namespace=\"cde\",app=\"paiements\"}[5m])) by (le))",
            "legendFormat": "P95"
          },
          {
            "expr": "histogram_quantile(0.99, sum(rate(http_server_requests_seconds_bucket{namespace=\"cde\",app=\"paiements\"}[5m])) by (le))",
            "legendFormat": "P99"
          }
        ]
      },
      {
        "title": "Kafka Consumer Lag",
        "type": "stat",
        "targets": [
          {
            "expr": "sum(kafka_consumergroup_lag_sum{consumergroup=\"paiements\"})"
          }
        ]
      },
      {
        "title": "Connexions DB actives",
        "type": "gauge",
        "targets": [
          {
            "expr": "sum(pg_stat_activity_count{datname=\"paiements_db\"})"
          }
        ]
      }
    ]
  }
}
```

### 9.4 OpenTelemetry Collector (DaemonSet)

```yaml
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector
  namespace: monitoring
spec:
  mode: daemonset
  config:
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
          http:
            endpoint: 0.0.0.0:4318
    processors:
      batch:
        send_batch_size: 1024
        timeout: 5s
      memory_limiter:
        check_interval: 1s
        limit_mib: 512
        spike_limit_mib: 128
      attributes:
        actions:
          - key: environment
            value: production
            action: upsert
    exporters:
      otlp/tempo:
        endpoint: tempo.monitoring.svc.cluster.local:4317
        tls:
          insecure: true
      loki:
        endpoint: http://loki.monitoring.svc.cluster.local:3100/loki/api/v1/push
      prometheus:
        endpoint: 0.0.0.0:8889
    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [memory_limiter, batch, attributes]
          exporters: [otlp/tempo]
        logs:
          receivers: [otlp]
          processors: [memory_limiter, batch]
          exporters: [loki]
        metrics:
          receivers: [otlp]
          processors: [memory_limiter, batch]
          exporters: [prometheus]
```

---

## 10. Procédures opérationnelles

### 10.1 Déploiement (Blue/Green via ArgoCD + Istio)

```bash
# 1. Vérifier l'état ArgoCD avant déploiement
argocd app get paiements --refresh

# 2. Le pipeline CI met à jour le tag image dans le repo Git
# ArgoCD détecte le changement et synchronise automatiquement

# 3. Vérifier le rollout
kubectl rollout status deployment/paiements -n cde --timeout=300s

# 4. Vérifier les métriques post-déploiement (5 min)
# Dashboard Grafana : paiements-overview
# Critères go/no-go :
#   - Taux d'erreur 5xx < 0.1%
#   - Latence P99 < 3s
#   - Pas d'alerte Prometheus
#   - Consumer lag Kafka stable
```

### 10.2 Rollback

```bash
# Rollback automatique ArgoCD (si le health check échoue)
# ArgoCD revient automatiquement à la dernière version saine

# Rollback manuel
argocd app rollback paiements

# Ou via kubectl
kubectl rollout undo deployment/paiements -n cde

# Rollback Istio (canary) : router 100% vers stable
kubectl apply -f - <<EOF
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: paiements-vs
  namespace: cde
spec:
  hosts:
    - paiements.cde.svc.cluster.local
  http:
    - route:
        - destination:
            host: paiements.cde.svc.cluster.local
            subset: stable
          weight: 100
EOF

# Vérifier
kubectl get pods -n cde -l app=paiements -o wide
argocd app get paiements
```

### 10.3 Scaling manuel d'urgence

```bash
# Scaling immédiat (bypass HPA)
kubectl scale deployment/paiements -n cde --replicas=8

# Vérifier la distribution AZ
kubectl get pods -n cde -l app=paiements \
  -o custom-columns='NAME:.metadata.name,NODE:.spec.nodeName,ZONE:.metadata.labels.topology\.kubernetes\.io/zone'

# Rétablir le HPA après l'incident
kubectl patch hpa paiements-hpa -n cde --type merge \
  -p '{"spec":{"minReplicas":3,"maxReplicas":12}}'
```

### 10.4 Procédure d'incident (run book résumé)

```
INCIDENT RESPONSE — SERVICE PAIEMENTS
======================================

SÉVÉRITÉ 1 (critique) : service indisponible ou taux d'erreur > 5%
  1. Alerte PagerDuty → SRE on-call (5 min)
  2. Vérifier le dashboard Grafana "paiements-overview"
  3. Vérifier les logs : kubectl logs -n cde -l app=paiements --tail=200
  4. Vérifier Istio : istioctl proxy-status
  5. Si rollout récent → rollback immédiat
  6. Si DB → vérifier pg_stat_activity, connexions PgBouncer
  7. Si Kafka → vérifier consumer lag, broker status
  8. Communiquer sur #incident-bank (Slack)
  9. Post-mortem dans les 48h (exigence DORA Art. 17)

SÉVÉRITÉ 2 (dégradation) : latence élevée ou erreurs intermittentes
  1. Alerte Slack → équipe paiements
  2. Analyser les traces (Grafana Tempo) pour identifier le bottleneck
  3. Vérifier le circuit breaker Resilience4j
  4. Si charge élevée → scaling manuel
  5. Documenter dans le ticket incident
```

### 10.5 Maintenance Kafka

```bash
# Vérifier l'état des brokers
kubectl exec -n kafka-prod bank-kafka-kafka-0 -- \
  bin/kafka-metadata.sh --snapshot /var/lib/kafka/data/__cluster_metadata-0/00000000000000000000.log --cluster-id

# Vérifier les consumer groups
kubectl exec -n kafka-prod bank-kafka-kafka-0 -- \
  bin/kafka-consumer-groups.sh --bootstrap-server localhost:9093 \
  --describe --all-groups

# Réassigner les partitions (si broker ajouté)
kubectl exec -n kafka-prod bank-kafka-kafka-0 -- \
  bin/kafka-reassign-partitions.sh --bootstrap-server localhost:9093 \
  --reassignment-json-file /tmp/reassignment.json --execute

# Rotation des certificats Strimzi (automatique via l'opérateur)
# Vérifier l'expiration :
kubectl get secret bank-kafka-cluster-ca-cert -n kafka-prod \
  -o jsonpath='{.data.ca\.crt}' | base64 -d | openssl x509 -noout -dates
```

---

## 11. Exemples de code

### 11.1 Service Spring Boot — Template Paiement

```java
// domain/model/Payment.java
package com.bank.paiements.domain.model;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public class Payment {
    private final UUID id;
    private final UUID accountId;
    private final BigDecimal amount;
    private final String currency;
    private final PaymentType type;
    private PaymentStatus status;
    private final UUID idempotencyKey;
    private final Instant createdAt;
    private Instant updatedAt;

    // Factory method — validation métier à la création
    public static Payment initier(UUID accountId, BigDecimal amount,
                                   String currency, PaymentType type,
                                   UUID idempotencyKey) {
        if (amount.compareTo(BigDecimal.ZERO) <= 0) {
            throw new IllegalArgumentException("Le montant doit être positif");
        }
        return new Payment(UUID.randomUUID(), accountId, amount, currency,
                          type, PaymentStatus.PENDING, idempotencyKey,
                          Instant.now(), Instant.now());
    }

    public void autoriser() {
        if (this.status != PaymentStatus.PENDING) {
            throw new IllegalStateException(
                "Transition invalide: " + this.status + " → AUTHORIZED");
        }
        this.status = PaymentStatus.AUTHORIZED;
        this.updatedAt = Instant.now();
    }

    public void executer() {
        if (this.status != PaymentStatus.AUTHORIZED) {
            throw new IllegalStateException(
                "Transition invalide: " + this.status + " → EXECUTED");
        }
        this.status = PaymentStatus.EXECUTED;
        this.updatedAt = Instant.now();
    }

    public void annuler(String raison) {
        if (this.status == PaymentStatus.EXECUTED) {
            throw new IllegalStateException("Impossible d'annuler un paiement exécuté");
        }
        this.status = PaymentStatus.CANCELLED;
        this.updatedAt = Instant.now();
    }

    // Constructor, getters omis pour la concision
    private Payment(UUID id, UUID accountId, BigDecimal amount, String currency,
                    PaymentType type, PaymentStatus status, UUID idempotencyKey,
                    Instant createdAt, Instant updatedAt) {
        this.id = id; this.accountId = accountId; this.amount = amount;
        this.currency = currency; this.type = type; this.status = status;
        this.idempotencyKey = idempotencyKey; this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    public UUID getId() { return id; }
    public PaymentStatus getStatus() { return status; }
    public UUID getAccountId() { return accountId; }
    public BigDecimal getAmount() { return amount; }
    public String getCurrency() { return currency; }
    public PaymentType getType() { return type; }
    public UUID getIdempotencyKey() { return idempotencyKey; }
}
```

### 11.2 Kafka Producer avec Outbox

```java
// infrastructure/messaging/PaymentEventPublisher.java
package com.bank.paiements.infrastructure.messaging;

import com.bank.paiements.domain.event.PaymentEvent;
import com.bank.paiements.domain.port.out.EventPublisher;
import com.bank.paiements.infrastructure.persistence.OutboxRepository;
import com.bank.paiements.infrastructure.persistence.entity.OutboxEntity;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Component
public class PaymentEventPublisher implements EventPublisher {

    private final OutboxRepository outboxRepository;
    private final ObjectMapper objectMapper;

    public PaymentEventPublisher(OutboxRepository outboxRepository,
                                  ObjectMapper objectMapper) {
        this.outboxRepository = outboxRepository;
        this.objectMapper = objectMapper;
    }

    @Override
    @Transactional  // Même transaction que la mutation métier
    public void publish(PaymentEvent event) {
        OutboxEntity outbox = new OutboxEntity();
        outbox.setId(UUID.randomUUID());
        outbox.setAggregateType("Payment");
        outbox.setAggregateId(event.getPaymentId());
        outbox.setEventType(event.getType().name());
        try {
            outbox.setPayload(objectMapper.writeValueAsString(event));
        } catch (Exception e) {
            throw new RuntimeException("Erreur de sérialisation de l'événement", e);
        }
        outbox.setPublished(false);
        outboxRepository.save(outbox);
        // Debezium lit la table outbox et publie sur Kafka
    }
}
```

### 11.3 Kafka Consumer (idempotent)

```java
// infrastructure/messaging/PaymentEventConsumer.java
package com.bank.paiements.infrastructure.messaging;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.support.Acknowledgment;
import org.springframework.stereotype.Component;

@Component
public class PaymentEventConsumer {

    private static final Logger log = LoggerFactory.getLogger(PaymentEventConsumer.class);
    private final IdempotencyStore idempotencyStore;
    private final Counter eventsProcessed;
    private final Counter eventsDuplicated;

    public PaymentEventConsumer(IdempotencyStore idempotencyStore,
                                 MeterRegistry meterRegistry) {
        this.idempotencyStore = idempotencyStore;
        this.eventsProcessed = Counter.builder("kafka.events.processed")
            .tag("topic", "comptes.solde.events")
            .register(meterRegistry);
        this.eventsDuplicated = Counter.builder("kafka.events.duplicated")
            .tag("topic", "comptes.solde.events")
            .register(meterRegistry);
    }

    @KafkaListener(
        topics = "comptes.solde.events",
        groupId = "paiements-comptes-consumer",
        containerFactory = "kafkaListenerContainerFactory"
    )
    public void onCompteSoldeEvent(ConsumerRecord<String, Object> record,
                                     Acknowledgment ack) {
        String eventId = record.headers()
            .lastHeader("eventId").value().toString();

        // Idempotence : vérifier si l'événement a déjà été traité
        if (idempotencyStore.alreadyProcessed(eventId)) {
            log.info("Événement {} déjà traité, skip", eventId);
            eventsDuplicated.increment();
            ack.acknowledge();
            return;
        }

        try {
            // Traitement métier
            processEvent(record.value());

            // Marquer comme traité
            idempotencyStore.markProcessed(eventId);
            eventsProcessed.increment();
            ack.acknowledge();

        } catch (Exception e) {
            log.error("Erreur traitement événement {}: {}", eventId, e.getMessage(), e);
            // Ne pas ack → retry automatique par Kafka
            // Après N retries → Dead Letter Topic (configuré dans le consumer factory)
        }
    }

    private void processEvent(Object event) {
        // Mise à jour du cache local de soldes
    }
}
```

### 11.4 Saga Temporal — Virement International

```java
// domain/saga/VirementInternationalWorkflow.java
package com.bank.virements.domain.saga;

import io.temporal.workflow.WorkflowInterface;
import io.temporal.workflow.WorkflowMethod;

@WorkflowInterface
public interface VirementInternationalWorkflow {
    @WorkflowMethod
    VirementResult executerVirement(VirementRequest request);
}

// infrastructure/saga/VirementInternationalWorkflowImpl.java
package com.bank.virements.infrastructure.saga;

import io.temporal.activity.ActivityOptions;
import io.temporal.common.RetryOptions;
import io.temporal.workflow.Workflow;
import org.slf4j.Logger;

import java.time.Duration;

public class VirementInternationalWorkflowImpl
        implements VirementInternationalWorkflow {

    private static final Logger log = Workflow.getLogger(
        VirementInternationalWorkflowImpl.class);

    private final CompteActivities comptes = Workflow.newActivityStub(
        CompteActivities.class,
        ActivityOptions.newBuilder()
            .setStartToCloseTimeout(Duration.ofSeconds(30))
            .setRetryOptions(RetryOptions.newBuilder()
                .setMaximumAttempts(3)
                .setInitialInterval(Duration.ofSeconds(1))
                .setBackoffCoefficient(2.0)
                .build())
            .build());

    private final AmlActivities aml = Workflow.newActivityStub(
        AmlActivities.class,
        ActivityOptions.newBuilder()
            .setStartToCloseTimeout(Duration.ofMinutes(2))
            .setRetryOptions(RetryOptions.newBuilder()
                .setMaximumAttempts(3).build())
            .build());

    private final SwiftActivities swift = Workflow.newActivityStub(
        SwiftActivities.class,
        ActivityOptions.newBuilder()
            .setStartToCloseTimeout(Duration.ofMinutes(5))
            .setRetryOptions(RetryOptions.newBuilder()
                .setMaximumAttempts(3).build())
            .build());

    private final AuditActivities audit = Workflow.newActivityStub(
        AuditActivities.class,
        ActivityOptions.newBuilder()
            .setStartToCloseTimeout(Duration.ofSeconds(10))
            .build());

    @Override
    public VirementResult executerVirement(VirementRequest req) {
        String sagaId = Workflow.getInfo().getWorkflowId();
        log.info("Début saga virement {} : {} {} → {}",
            sagaId, req.getMontant(), req.getDevise(), req.getBeneficiaire());

        // Étape 1 : Vérification AML
        audit.logEtape(sagaId, "AML_CHECK_START");
        AmlCheckResult amlResult = aml.verifierAml(
            req.getDebiteur(), req.getBeneficiaire(), req.getMontant());

        if (!amlResult.isApprouve()) {
            audit.logEtape(sagaId, "AML_REFUSE");
            return VirementResult.rejete("AML_REFUSE", amlResult.getRaison());
        }
        audit.logEtape(sagaId, "AML_CHECK_OK");

        // Étape 2 : Vérification solde et réservation
        audit.logEtape(sagaId, "DEBIT_START");
        comptes.debiter(req.getCompteDebiteur(), req.getMontant(), req.getDevise());
        audit.logEtape(sagaId, "DEBIT_OK");

        try {
            // Étape 3 : Émission SWIFT
            audit.logEtape(sagaId, "SWIFT_SEND_START");
            SwiftConfirmation swiftConf = swift.emettre(req.toSwiftMessage());
            audit.logEtape(sagaId, "SWIFT_SEND_OK", swiftConf.getReference());

            // Étape 4 : Confirmation
            comptes.confirmerVirement(req.getCompteDebiteur(),
                                      swiftConf.getReference());
            audit.logEtape(sagaId, "VIREMENT_CONFIRME");

            return VirementResult.confirme(swiftConf.getReference());

        } catch (Exception e) {
            // COMPENSATION : re-crédit du compte
            log.warn("Échec SWIFT, compensation en cours: {}", e.getMessage());
            audit.logEtape(sagaId, "COMPENSATION_START");

            comptes.crediter(req.getCompteDebiteur(), req.getMontant(),
                            req.getDevise(),
                            "COMPENSATION_" + sagaId);

            audit.logEtape(sagaId, "COMPENSATION_OK");
            return VirementResult.echoue(e.getMessage());
        }
    }
}
```

### 11.5 Chiffrement Vault Transit (données PCI)

```java
// infrastructure/security/VaultTransitEncryptor.java
package com.bank.paiements.infrastructure.security;

import org.springframework.stereotype.Component;
import org.springframework.vault.core.VaultTransitOperations;
import org.springframework.vault.support.Ciphertext;
import org.springframework.vault.support.Plaintext;

@Component
public class VaultTransitEncryptor {

    private static final String CARD_DATA_KEY = "card-data-key";
    private final VaultTransitOperations transitOps;

    public VaultTransitEncryptor(VaultTransitOperations transitOps) {
        this.transitOps = transitOps;
    }

    /**
     * Chiffre un PAN (numéro de carte) via Vault Transit.
     * Le PAN en clair ne transite jamais hors du service.
     * PCI-DSS Req. 3 : protection des données de carte stockées.
     */
    public String encryptPan(String pan) {
        Ciphertext ciphertext = transitOps.encrypt(CARD_DATA_KEY,
            Plaintext.of(pan));
        return ciphertext.getCiphertext();
    }

    /**
     * Déchiffre un PAN. Accès restreint par la policy Vault.
     */
    public String decryptPan(String encryptedPan) {
        Plaintext plaintext = transitOps.decrypt(CARD_DATA_KEY,
            Ciphertext.of(encryptedPan));
        return plaintext.asString();
    }
}
```

---

## 12. Checklist de validation

### 12.1 Checklist pré-déploiement

| # | Vérification | Commande / Outil | Critère |
|---|-------------|------------------|---------|
| 1 | Image scannée (Trivy) | Pipeline CI `build-image` | 0 CVE Critical/High non corrigée |
| 2 | Image signée (Cosign) | `cosign verify --key ... harbor.internal/bank/paiements:tag` | Signature valide |
| 3 | Tests unitaires | Pipeline CI `unit-tests` | Couverture > 80%, 0 échec |
| 4 | Tests d'intégration | Pipeline CI `integration-tests` | 0 échec |
| 5 | Tests de contrat | Pipeline CI `contract-tests` | 0 régression API |
| 6 | SAST (Semgrep) | Pipeline CI `sast` | 0 finding Critical/High |
| 7 | Dependency check (OWASP) | Pipeline CI `dependency-check` | CVSS < 7 |
| 8 | Migration Flyway | `./mvnw flyway:validate` | Migrations cohérentes |
| 9 | Schéma Avro compatible | Schema Registry compatibility check | BACKWARD compatible |
| 10 | Manifests K8s valides | `kubectl apply --dry-run=server` | Pas d'erreur |
| 11 | Policies OPA/Gatekeeper | `gator verify` | Pas de violation |

### 12.2 Checklist post-déploiement

| # | Vérification | Outil | Critère |
|---|-------------|-------|---------|
| 1 | Pods running | `kubectl get pods -n cde -l app=paiements` | Tous les pods Ready |
| 2 | Health checks | `curl /actuator/health` | Status UP |
| 3 | Métriques Prometheus | Dashboard Grafana | Scraping OK |
| 4 | Traces Tempo | Grafana Explore → Tempo | Traces visibles |
| 5 | Taux d'erreur | Dashboard Grafana | < 0.1% pendant 5 min |
| 6 | Latence P99 | Dashboard Grafana | < 3s |
| 7 | Consumer lag Kafka | Dashboard Kafka | Stable, < 1000 |
| 8 | Circuit breakers | Métriques Resilience4j | Tous CLOSED |
| 9 | mTLS Istio | `istioctl proxy-status` | SYNCED, mTLS OK |
| 10 | ArgoCD sync | `argocd app get paiements` | Synced, Healthy |

### 12.3 Checklist conformité PCI-DSS (CDE)

| Req. | Exigence | Implémentation | Vérifié |
|------|----------|----------------|---------|
| 1 | Segmentation réseau | Cilium NetworkPolicy deny-all + whitelist, namespace CDE isolé | ☐ |
| 2 | Configuration sécurisée | Pod Security Standards restricted, OPA Gatekeeper | ☐ |
| 3 | Protection données stockées | Vault Transit (chiffrement PAN), StorageClass encrypted | ☐ |
| 4 | Chiffrement en transit | Istio mTLS STRICT, Cilium WireGuard, TLS PostgreSQL | ☐ |
| 6 | Dev sécurisé | Trivy, Cosign, SBOM, SAST Semgrep, OWASP dependency-check | ☐ |
| 7 | Contrôle d'accès | Keycloak RBAC, K8s RBAC, Vault ACL, AuthorizationPolicy Istio | ☐ |
| 8 | Authentification | Keycloak OAuth2/OIDC, MFA, password policy 12 chars | ☐ |
| 10 | Logging/monitoring | pgAudit, K8s audit logs, Falco, ELK/Loki, rétention 12 mois | ☐ |
| 11 | Tests de sécurité | Pen test K8s, scan continu Trivy, chaos testing | ☐ |

### 12.4 Checklist DORA

| Article | Exigence | Implémentation | Vérifié |
|---------|----------|----------------|---------|
| 5-16 | Gestion des risques ICT | Architecture zero trust, defense in depth | ☐ |
| 11-12 | PCA/PRA | Multi-AZ EKS, PDB, backup CNPG, Kafka replication | ☐ |
| 17-23 | Reporting incidents | Falco détection, alerting Prometheus, runbooks, post-mortem 48h | ☐ |
| 24-27 | Tests résilience | Chaos engineering (cluster non-prod), DR drills | ☐ |
| 28-44 | Risques tiers ICT | Stack self-hosted (Vault, Keycloak, ELK), audit AWS DORA | ☐ |

---

## Annexe A : Mapping services → namespaces → node pools

| Service | Namespace | Node Pool | CDE | Base de données |
|---------|-----------|-----------|-----|-----------------|
| Paiements | `cde` | `cde` | Oui | `paiements-db` (CNPG, 3 replicas) |
| Virements | `cde` | `cde` | Oui | `virements-db` (CNPG, 3 replicas) |
| Comptes | `bank-services` | `general` | Non | `comptes-db` (CNPG, 3 replicas) |
| Crédits | `bank-services` | `general` | Non | `credits-db` (CNPG, 3 replicas) |
| KYC/AML | `bank-services` | `general` | Non | `kyc-db` (CNPG, 3 replicas) |
| Reporting | `bank-services` | `general` | Non | `reporting-db` (CNPG + TimescaleDB) |
| Notification | `bank-services` | `general` | Non | `notification-db` (CNPG, 2 replicas) |
| Audit | `bank-services` | `general` | Non | `audit-db` (CNPG + TimescaleDB) |
| Référentiel Client | `bank-services` | `general` | Non | `referentiel-db` (CNPG, 3 replicas) |

## Annexe B : Convention de nommage Kafka topics

```
Format : <domaine>.<entite>.<type>
Types  : events | commands | cdc.events | dead-letter

Exemples :
  paiements.transaction.events       — Événements métier
  paiements.transaction.cdc.events   — CDC Debezium
  paiements.transaction.dead-letter  — Dead letter queue
  comptes.solde.events
  virements.ordre.events
  virements.ordre.commands
  audit.trail.events
  notification.send.commands
  kyc.verification.events
```

## Annexe C : Ports standards

| Port | Usage |
|------|-------|
| 8080 | HTTP (REST API, Actuator) |
| 6565 | gRPC |
| 9090 | Prometheus metrics (infra) |
| 5432 | PostgreSQL |
| 9093 | Kafka (TLS) |
| 8443 | Keycloak (HTTPS) |
| 8200 | Vault (HTTPS) |
| 8001 | Kong Admin API |
| 15090 | Istio Envoy Prometheus |
