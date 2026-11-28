export type DeviceStatus = "online" | "offline" | "warning" | "unknown";

export interface Device {
  id: number;
  name: string;
  ip_address: string;
  mac_address: string | null;
  hostname: string | null;
  vendor: string | null;
  status: DeviceStatus;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  first_seen: string;
  last_seen: string;
  is_blocked: boolean;
  is_simulated: boolean;
}

export interface NetworkHealth {
  score: number;
  label: "Excellent" | "Good" | "Fair" | "Poor" | "Critical";
  breakdown: {
    availability: number;
    latency: number;
    packet_loss: number;
    incidents: number;
  };
  weights: {
    availability: number;
    latency: number;
    packet_loss: number;
    incidents: number;
  };
  explanation: string[];
  trend_pct: number | null;
  trend_reference: string | null;
  devices_total: number;
  devices_online: number;
  devices_offline: number;
  active_incidents: number;
}

export interface HealthHistoryPoint {
  recorded_at: string;
  score: number;
  label: string;
}

export interface MetricPoint {
  recorded_at: string;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  is_reachable: boolean;
}

export interface MetricSummary {
  device_id: number;
  range: string;
  points: MetricPoint[];
  current_latency_ms: number | null;
  avg_latency_ms: number | null;
  min_latency_ms: number | null;
  max_latency_ms: number | null;
  current_packet_loss_pct: number | null;
  avg_packet_loss_pct: number | null;
}

export interface MonitoringStatus {
  interval_seconds: number;
  last_run_at: string | null;
  last_run_summary: {
    network_scanned: string;
    hosts_checked: number;
    devices_online: number;
    new_devices: number;
  } | null;
  last_error: string | null;
}

export interface AffectedDevice {
  id: number;
  name: string;
  ip_address: string;
}

export type IncidentSeverity = "info" | "warning" | "high" | "critical";
export type IncidentStatus = "open" | "acknowledged" | "resolved";
export type IncidentType = "device_offline" | "high_latency" | "packet_loss" | "segment_failure";

export interface Incident {
  id: number;
  incident_type: IncidentType;
  severity: IncidentSeverity;
  status: IncidentStatus;
  title: string;
  description: string;
  affected_devices: AffectedDevice[];
  is_simulated: boolean;
  created_at: string;
  resolved_at: string | null;
}

export interface IncidentEvent {
  id: number;
  event_type: string;
  message: string;
  created_at: string;
}

export interface IncidentDetail extends Incident {
  observed_evidence: string;
  possible_cause: string;
  recommended_action: string;
  events: IncidentEvent[];
}

export interface AnalyticsHealthPoint {
  recorded_at: string;
  score: number;
}
export interface AnalyticsLatencyPoint {
  bucket_time: string;
  avg_latency_ms: number | null;
}
export interface AnalyticsPacketLossPoint {
  bucket_time: string;
  avg_packet_loss_pct: number | null;
}
export interface AnalyticsDeviceStatusPoint {
  bucket_time: string;
  reachable_samples: number;
  unreachable_samples: number;
}
export interface AnalyticsIncidentPoint {
  bucket_time: string;
  count: number;
}
export interface AnalyticsDeviceRanking {
  device_id: number;
  name: string;
  ip_address: string;
  unreachable_samples?: number;
  avg_latency_ms?: number;
}

export interface AnalyticsSummary {
  range: string;
  since: string;
  until: string;
  health_history: AnalyticsHealthPoint[];
  latency_series: AnalyticsLatencyPoint[];
  packet_loss_series: AnalyticsPacketLossPoint[];
  device_status_series: AnalyticsDeviceStatusPoint[];
  incidents_series: AnalyticsIncidentPoint[];
  unstable_devices: AnalyticsDeviceRanking[];
  highest_latency_devices: AnalyticsDeviceRanking[];
  sample_count: number;
}

export type TopologyNodeType =
  | "gateway"
  | "switch"
  | "access_point"
  | "laptop"
  | "desktop"
  | "phone"
  | "tv"
  | "printer"
  | "device";

export interface TopologyNode {
  id: string;
  label: string;
  node_type: TopologyNodeType;
  status: string;
  ip_address: string | null;
  device_id: number | null;
  is_simulated: boolean;
}

export interface TopologyEdge {
  id: string;
  source: string;
  target: string;
  is_simulated: boolean;
}

export interface TopologyData {
  nodes: TopologyNode[];
  edges: TopologyEdge[];
  gateway_detected: boolean;
  gateway_ip: string | null;
  is_demo: boolean;
  note: string;
}

export interface AffectedDeviceSummary {
  device_id: number;
  name: string;
  ip_address: string;
  unreachable_samples: number;
}

export interface Report {
  id: number;
  period_label: string;
  period_start: string;
  period_end: string;
  generated_at: string;
  generated_by: string;
  total_devices: number;
  avg_devices_online: number;
  avg_devices_offline: number;
  avg_latency_ms: number | null;
  avg_packet_loss_pct: number | null;
  health_score: number;
  incidents_total: number;
  incidents_critical: number;
  incidents_high: number;
  most_affected_devices: AffectedDeviceSummary[];
  recommendations: string[];
}

export interface AuditLog {
  id: number;
  actor: string;
  action: string;
  target: string;
  result: string;
  reason: string | null;
  created_at: string;
}

export interface SentinelAIResponse {
  summary: string;
  possible_cause: string;
  recommended_steps: string[];
  evidence: Record<string, unknown>;
  source: "ai" | "fallback_rule_engine" | "ai_error";
  ai_configured: boolean;
}

export interface DemoScenarioResult {
  scenario: string;
  devices_affected: string[];
  incidents_created: number;
  incidents_resolved: number;
  health_score: number;
}

export interface DemoStatus {
  demo_devices_exist: boolean;
  demo_device_count: number;
  available_scenarios: string[];
}

export interface EditableSettings {
  monitor_interval_seconds: number;
  latency_warning_ms: number;
  latency_critical_ms: number;
  packet_loss_warning_pct: number;
  packet_loss_critical_pct: number;
}

export interface ReadOnlySettingsInfo {
  network_range: string;
  ai_configured: boolean;
  ai_provider: string;
  ai_model: string;
  demo_mode: boolean;
  network_controller: string;
  network_controller_is_real: boolean;
  environment: string;
}

export interface SettingsResponse {
  editable: EditableSettings;
  read_only: ReadOnlySettingsInfo;
}

export interface NetworkInterface {
  name: string;
  ip_address: string;
  netmask: string;
  network_cidr: string;
}

export interface NetworkInterfacesResponse {
  interfaces: NetworkInterface[];
  suggested_target: string;
}

export interface SystemStatus {
  app_name: string;
  environment: string;
  demo_mode: boolean;
  ai_configured: boolean;
  ai_provider: string;
  network_controller: string;
  network_controller_is_real: boolean;
}
