#!/bin/bash
# Test the full tenant provisioning strategy against infra01
# Simulates what the Ansible roles do, using oc commands directly
# Tests: namespace creation, quotas, network policies, secrets, app deployment
#
# Usage:
#   ./scripts/test-tenant-provision.sh pilot      # Test Tier 1 (MAAS key only)
#   ./scripts/test-tenant-provision.sh partner     # Test Tier 2 (full demo)
#   ./scripts/test-tenant-provision.sh dedicated   # Test Tier 3 (demo + CPU inference)
#   ./scripts/test-tenant-provision.sh teardown    # Remove test tenant

set -euo pipefail

TIER="${1:-partner}"
GUID="${TEST_GUID:-test01}"
INTERNAL_REGISTRY="image-registry.openshift-image-registry.svc:5000"
SOURCE_NS="intel-rh-demo"
LITELLM_API_BASE="${LITELLM_API_BASE:-https://litellm-prod.apps.maas.redhatworkshops.io}"
LITELLM_API_KEY="${LITELLM_API_KEY:-}"
POSTGRES_PASSWORD="$(openssl rand -base64 12 2>/dev/null || echo testpass123)"

# Namespace naming matches agnosticv config
case "$TIER" in
  pilot)     NS="user-${GUID}-intel-inference-pilot" ;;
  partner)   NS="user-${GUID}-intel-inference" ;;
  dedicated) NS="user-${GUID}-intel-inference-dedicated" ;;
  teardown)
    echo "=== Teardown ==="
    for suffix in intel-inference-pilot intel-inference intel-inference-dedicated; do
      oc delete namespace "user-${GUID}-${suffix}" --wait=false 2>/dev/null && echo "  Deleted user-${GUID}-${suffix}" || true
    done
    exit 0
    ;;
  *)
    echo "Usage: $0 [pilot|partner|dedicated|teardown]"
    exit 1
    ;;
esac

if [ -z "$LITELLM_API_KEY" ] && [ "$TIER" != "pilot" ]; then
  echo "ERROR: LITELLM_API_KEY not set"
  exit 1
fi

echo "=== Testing Tier: $TIER ==="
echo "  Namespace: $NS"
echo "  GUID: $GUID"
echo ""

# Step 1: Create namespace with labels
echo "--- Step 1: Namespace ---"
cat <<EOF | oc apply -f -
apiVersion: v1
kind: Namespace
metadata:
  name: $NS
  labels:
    tenant: user-$GUID
    tier: $TIER
    managed-by: intel-rh-platform
EOF

# Step 2: Resource quota
echo "--- Step 2: Resource Quota ---"
case "$TIER" in
  pilot)     CPU=2;  MEM=4Gi;  STOR=5Gi ;;
  partner)   CPU=20; MEM=32Gi; STOR=50Gi ;;
  dedicated) CPU=40; MEM=64Gi; STOR=100Gi ;;
esac

cat <<EOF | oc apply -f -
apiVersion: v1
kind: ResourceQuota
metadata:
  name: tenant-quota
  namespace: $NS
spec:
  hard:
    limits.cpu: "$CPU"
    requests.cpu: "$CPU"
    limits.memory: $MEM
    requests.memory: $MEM
    requests.storage: $STOR
EOF

# Step 3: Limit Range
echo "--- Step 3: Limit Range ---"
cat <<EOF | oc apply -f -
apiVersion: v1
kind: LimitRange
metadata:
  name: tenant-limits
  namespace: $NS
spec:
  limits:
  - default:
      cpu: "2"
      memory: 4Gi
    defaultRequest:
      cpu: 100m
      memory: 256Mi
    type: Container
EOF

# Pilot tier stops here — just namespace + quota
if [ "$TIER" = "pilot" ]; then
  echo ""
  echo "=== Pilot tier provisioned ==="
  echo "  Namespace: $NS"
  echo "  Quota: ${CPU} CPU, ${MEM} memory"
  echo "  MAAS endpoint: $LITELLM_API_BASE"
  echo "  (Use project-level API key for MAAS access)"
  oc get quota -n "$NS"
  exit 0
fi

# Step 4: Secrets (partner + dedicated)
echo "--- Step 4: Secrets ---"
cat <<EOF | oc apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: gateway-config
  namespace: $NS
type: Opaque
stringData:
  LITELLM_API_KEY: "$LITELLM_API_KEY"
  LITELLM_API_BASE: "$LITELLM_API_BASE"
---
apiVersion: v1
kind: Secret
metadata:
  name: postgres-credentials
  namespace: $NS
type: Opaque
stringData:
  POSTGRES_USER: gateway
  POSTGRES_PASSWORD: "$POSTGRES_PASSWORD"
  DATABASE_URL: "postgresql://gateway:${POSTGRES_PASSWORD}@postgres.${NS}.svc:5432/gateway"
  POSTGRESQL_DATABASE: gateway
EOF

# Step 5: Deploy via Helm (using internal registry images)
echo "--- Step 5: Deploy via Helm ---"
DEMO_REPO="${DEMO_REPO_ROOT:-$HOME/Documents/red_hat_intel_partner_demo}"
cd "$DEMO_REPO/helm"

HELM_ARGS="--set namespace=$NS"
HELM_ARGS="$HELM_ARGS --set gateway.image=$INTERNAL_REGISTRY/$SOURCE_NS/inference-gateway:latest"
HELM_ARGS="$HELM_ARGS --set frontend.image=$INTERNAL_REGISTRY/$SOURCE_NS/inference-frontend:latest"
HELM_ARGS="$HELM_ARGS --set postgres.password=$POSTGRES_PASSWORD"
HELM_ARGS="$HELM_ARGS --set litellm.apiBase=$LITELLM_API_BASE"
HELM_ARGS="$HELM_ARGS --set litellm.apiKey=$LITELLM_API_KEY"
HELM_ARGS="$HELM_ARGS --set postgres.image=pgvector/pgvector:pg15"

if [ "$TIER" = "dedicated" ]; then
  HELM_ARGS="$HELM_ARGS --set localCpuInference.enabled=true"
  HELM_ARGS="$HELM_ARGS --set localCpuInference.image=$INTERNAL_REGISTRY/$SOURCE_NS/inference-gateway:latest"
fi

eval helm upgrade --install "intel-$GUID" . --namespace "$NS" $HELM_ARGS --wait --timeout 180s

# Step 6: Health check
echo ""
echo "--- Step 6: Health Check ---"
sleep 5
oc get pods -n "$NS"

GW_POD=$(oc get pod -n "$NS" -l app=inference-gateway -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
if [ -n "$GW_POD" ]; then
  echo ""
  echo "  Gateway health:"
  oc exec -n "$NS" "$GW_POD" -- curl -s http://localhost:8080/health 2>/dev/null || echo "  (not ready yet)"
fi

echo ""
echo "=== $TIER tier provisioned ==="
echo "  Namespace: $NS"
echo "  Quota: ${CPU} CPU, ${MEM} memory"
echo "  Tier: $TIER"
ROUTE=$(oc get route -n "$NS" -o jsonpath='{.items[0].spec.host}' 2>/dev/null || echo "no route yet")
echo "  Route: https://$ROUTE"
