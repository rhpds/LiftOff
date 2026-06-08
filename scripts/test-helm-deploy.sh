#!/bin/bash
# Test the Helm-based deployment strategy against infra01
# Uses internal registry images — no quay.io access needed
#
# Usage:
#   ./scripts/test-helm-deploy.sh              # Deploy to test namespace
#   ./scripts/test-helm-deploy.sh teardown     # Remove test deployment
#   ./scripts/test-helm-deploy.sh status       # Check status

set -euo pipefail

NAMESPACE="${TEST_NAMESPACE:-intel-rh-test}"
RELEASE="intel-inference-test"
INTERNAL_REGISTRY="image-registry.openshift-image-registry.svc:5000"
SOURCE_NS="intel-rh-demo"
LITELLM_API_BASE="${LITELLM_API_BASE:-https://litellm-prod.apps.maas.redhatworkshops.io}"
LITELLM_API_KEY="${LITELLM_API_KEY:-}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-testpass123}"
DEMO_REPO_ROOT="${DEMO_REPO_ROOT:-$HOME/Documents/red_hat_intel_partner_demo}"

ACTION="${1:-deploy}"

case "$ACTION" in
  deploy)
    echo "=== Deploying Intel demo to $NAMESPACE via Helm ==="

    # Validate
    if [ -z "$LITELLM_API_KEY" ]; then
      echo "ERROR: LITELLM_API_KEY not set. Export it from your .env:"
      echo "  export LITELLM_API_KEY=sk-..."
      exit 1
    fi

    oc whoami > /dev/null 2>&1 || { echo "ERROR: Not logged into OpenShift"; exit 1; }

    # Create namespace
    oc create namespace "$NAMESPACE" --dry-run=client -o yaml | oc apply -f - 2>/dev/null
    echo "  Namespace: $NAMESPACE"

    # Deploy via Helm
    cd "$DEMO_REPO_ROOT/helm"
    helm upgrade --install "$RELEASE" . \
      --namespace "$NAMESPACE" \
      --set namespace="$NAMESPACE" \
      --set gateway.image="$INTERNAL_REGISTRY/$SOURCE_NS/inference-gateway:latest" \
      --set frontend.image="$INTERNAL_REGISTRY/$SOURCE_NS/inference-frontend:latest" \
      --set postgres.password="$POSTGRES_PASSWORD" \
      --set litellm.apiBase="$LITELLM_API_BASE" \
      --set litellm.apiKey="$LITELLM_API_KEY" \
      --set postgres.image="pgvector/pgvector:pg15" \
      --wait --timeout 180s

    echo ""
    echo "=== Deployment complete ==="
    echo "  Namespace: $NAMESPACE"
    echo "  Pods:"
    oc get pods -n "$NAMESPACE"
    echo ""

    # Get routes
    ROUTE=$(oc get route -n "$NAMESPACE" -o jsonpath='{.items[0].spec.host}' 2>/dev/null || echo "no route")
    echo "  Route: https://$ROUTE"
    echo ""

    # Health check
    GW_POD=$(oc get pod -n "$NAMESPACE" -l app=inference-gateway -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    if [ -n "$GW_POD" ]; then
      echo "  Health:"
      oc exec -n "$NAMESPACE" "$GW_POD" -- curl -s http://localhost:8080/health 2>/dev/null | head -1
    fi
    ;;

  teardown)
    echo "=== Tearing down $NAMESPACE ==="
    helm uninstall "$RELEASE" --namespace "$NAMESPACE" 2>/dev/null || true
    oc delete namespace "$NAMESPACE" --wait=false 2>/dev/null || true
    echo "  Done"
    ;;

  status)
    echo "=== Status: $NAMESPACE ==="
    oc get pods -n "$NAMESPACE" 2>/dev/null || echo "  Namespace not found"
    ;;

  *)
    echo "Usage: $0 [deploy|teardown|status]"
    exit 1
    ;;
esac
