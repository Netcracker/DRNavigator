{{/*
Find Docker image — checks deployDescriptor (NC Application Deployer) first, falls back to default.
Dictionary keys: SERVICE_NAME, vals (.Values), default (fallback image string)
*/}}
{{- define "find_image" -}}
  {{- $image := .default -}}
  {{- if .vals.ignoreDeployDescriptor -}}
    {{/* just skip and use default */}}
  {{- else if .vals.deployDescriptor -}}
    {{- if index .vals.deployDescriptor .SERVICE_NAME -}}
      {{- $image = (index .vals.deployDescriptor .SERVICE_NAME "image") -}}
    {{- end -}}
  {{- end -}}
  {{ printf "%s" $image }}
{{- end -}}

{{/*
Return the appropriate host for ingress.
*/}}
{{- define "site-manager.ingress.host" -}}
  {{- if .Values.ingress.name }}
    {{- .Values.ingress.name }}
  {{- else -}}
    {{- printf "site-manager-%s.%s" .Release.Namespace .Values.CLOUD_PUBLIC_HOST }}
  {{- end -}}
{{- end -}}
{{/*
Return GATEWAY_SYSTEM_TYPE, defaulting to "legacy-ingress" when it is not set.
It may hold several comma-separated values (e.g. "legacy-ingress,gateway-api-default"),
so always check it with "contains", never with "eq".
*/}}
{{- define "site-manager.gatewaySystemType" -}}
  {{- .Values.GATEWAY_SYSTEM_TYPE | default "legacy-ingress" -}}
{{- end -}}
{{/*
Labels shared by Ingress and HTTPRoute. Per DEVOPS-012, HTTPRoute must carry the same labels as Ingress.
*/}}
{{- define "site-manager.ingress.labels" -}}
app: {{ .Chart.Name }}
app.kubernetes.io/name: '{{ .Values.SERVICE_NAME }}'
app.kubernetes.io/component: 'backend'
app.kubernetes.io/part-of: '{{ .Values.SERVICE_NAME }}'
app.kubernetes.io/managed-by: '{{ .Values.MANAGED_BY }}'
deployment.netcracker.com/ingress-audience-type: "ops-user"
deployment.netcracker.com/ingress-type: "private-network"
{{- end -}}
{{/*
Return the appropriate apiVersion for ingress.
*/}}
{{- define "site-manager.ingress.apiVersion" -}}
  {{- if and (.Capabilities.APIVersions.Has "networking.k8s.io/v1") (semverCompare ">= 1.19-0" .Capabilities.KubeVersion.Version) -}}
      {{- print "networking.k8s.io/v1" -}}
  {{- else if .Capabilities.APIVersions.Has "networking.k8s.io/v1beta1" -}}
    {{- print "networking.k8s.io/v1beta1" -}}
  {{- else -}}
    {{- print "extensions/v1beta1" -}}
  {{- end -}}
{{- end -}}
{{/*
DNS names used to generate SSL certificate with "Subject Alternative Name" field
*/}}
{{- define "site-manager.certDnsNames" -}}
  {{- $dnsNames := list "localhost" "site-manager" (printf "%s.%s" "site-manager" .Release.Namespace)  (printf "%s.%s.svc" "site-manager" .Release.Namespace) -}}
  {{- $dnsNames = append $dnsNames (include "site-manager.ingress.host" .) -}}
  {{- $dnsNames = concat $dnsNames .Values.tls.generateCerts.subjectAlternativeName.additionalDnsNames -}}
  {{- $dnsNames | toYaml -}}
{{- end -}}
{{/*
IP addresses used to generate SSL certificate with "Subject Alternative Name" field
*/}}
{{- define "site-manager.certIpAddresses" -}}
  {{- $ipAddresses := list "127.0.0.1" -}}
  {{- $ipAddresses = concat $ipAddresses .Values.tls.generateCerts.subjectAlternativeName.additionalIpAddresses -}}
  {{- $ipAddresses | toYaml -}}
{{- end -}}

{{- define "securityContext" -}}
    securityContext:
        {{- .Values.securityContext | toYaml | nindent 8  }}
        {{- if eq (default "" .Values.PAAS_PLATFORM) "KUBERNETES" }}
        runAsUser: 1001
        runAsGroup: 1001
        {{- end -}}
{{- end -}}

{{/*
Labels for the integration tests resources
*/}}
{{- define "site-manager.integrationTests.labels" -}}
app: site-manager-integration-tests
name: site-manager-integration-tests
app.kubernetes.io/name: site-manager-integration-tests
app.kubernetes.io/component: integration-tests
app.kubernetes.io/part-of: '{{ .Values.SERVICE_NAME }}'
app.kubernetes.io/managed-by: '{{ .Values.MANAGED_BY }}'
app.kubernetes.io/technology: python
{{- end -}}

{{- define "paas-geo-monitor.port" -}}
  {{- print ( default 8080 .Values.paasGeoMonitor.config.port ) -}}
{{- end -}}
