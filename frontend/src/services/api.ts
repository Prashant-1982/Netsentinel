import type {
  AnalyticsSummary,
  AuditLog,
  DemoScenarioResult,
  DemoStatus,
  Device,
  EditableSettings,
  HealthHistoryPoint,
  Incident,
  IncidentDetail,
  MetricSummary,
  MonitoringStatus,
  NetworkHealth,
  NetworkInterfacesResponse,
  Report,
  SentinelAIResponse,
  SettingsResponse,
  SystemStatus,
  TopologyData,
} from "../types";

const TOKEN_KEY = "netsentinel_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  me: () => request<{ username: string }>("/auth/me"),

  getDevices: (params?: {
    status?: string;
    search?: string;
    high_latency?: boolean;
    packet_loss?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.search) qs.set("search", params.search);
    if (params?.high_latency) qs.set("high_latency", "true");
    if (params?.packet_loss) qs.set("packet_loss", "true");
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<Device[]>(`/devices${suffix}`);
  },

  getDevice: (id: number) => request<Device>(`/devices/${id}`),

  getDeviceMetrics: (id: number, range: "1h" | "6h" | "24h" | "7d") =>
    request<MetricSummary>(`/devices/${id}/metrics?range=${range}`),

  getMonitoringStatus: () => request<MonitoringStatus>("/network/monitoring/status"),

  discoverDevices: (network_cidr?: string) =>
    request<{
      network_scanned: string;
      hosts_checked: number;
      devices_online: number;
      new_devices: number;
      updated_devices: number;
      devices_marked_offline: number;
    }>("/network/discover", {
      method: "POST",
      body: JSON.stringify({ network_cidr: network_cidr || null }),
    }),

  blockDevice: (id: number, reason?: string) =>
    request(`/devices/${id}/block`, { method: "POST", body: JSON.stringify({ reason }) }),

  unblockDevice: (id: number, reason?: string) =>
    request(`/devices/${id}/unblock`, { method: "POST", body: JSON.stringify({ reason }) }),

  disconnectDevice: (id: number, reason?: string) =>
    request(`/devices/${id}/disconnect`, { method: "POST", body: JSON.stringify({ reason }) }),

  getNetworkHealth: () => request<NetworkHealth>("/network/health"),

  getHealthHistory: (hours = 24) =>
    request<HealthHistoryPoint[]>(`/network/health/history?hours=${hours}`),

  getSystemStatus: () => request<SystemStatus>("/system/status"),

  getIncidents: (params?: { status?: string; severity?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.severity) qs.set("severity", params.severity);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<Incident[]>(`/incidents${suffix}`);
  },

  getIncident: (id: number) => request<IncidentDetail>(`/incidents/${id}`),

  acknowledgeIncident: (id: number, reason?: string) =>
    request<Incident>(`/incidents/${id}/acknowledge`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  resolveIncident: (id: number, reason?: string) =>
    request<Incident>(`/incidents/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  getAnalyticsSummary: (range: "1h" | "6h" | "24h" | "7d" | "30d") =>
    request<AnalyticsSummary>(`/analytics/summary?range=${range}`),

  getTopology: (demo = false) => request<TopologyData>(`/topology?demo=${demo}`),

  getReports: () => request<Report[]>("/reports"),

  getReport: (id: number) => request<Report>(`/reports/${id}`),

  generateReport: (period: "24h" | "7d" | "30d") =>
    request<Report>("/reports/generate", { method: "POST", body: JSON.stringify({ period }) }),

  downloadReport: async (id: number, periodLabel: string) => {
    const token = getToken();
    const res = await fetch(`/api/reports/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error(`Download failed: ${res.status}`);
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `netsentinel-report-${periodLabel}.md`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  getAuditLogs: (params?: { action?: string; actor?: string }) => {
    const qs = new URLSearchParams();
    if (params?.action) qs.set("action", params.action);
    if (params?.actor) qs.set("actor", params.actor);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<AuditLog[]>(`/audit-logs${suffix}`);
  },

  askSentinelAI: (question: string) =>
    request<SentinelAIResponse>("/ai-assistant/ask", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),

  getDemoStatus: () => request<DemoStatus>("/demo/status"),

  triggerDemoScenario: (scenario: string) =>
    request<DemoScenarioResult>("/demo/scenario", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    }),

  getSettings: () => request<SettingsResponse>("/settings"),

  updateSettings: (payload: Partial<EditableSettings>) =>
    request<SettingsResponse>("/settings", { method: "PUT", body: JSON.stringify(payload) }),

  getNetworkInterfaces: () => request<NetworkInterfacesResponse>("/network/interfaces"),
};
