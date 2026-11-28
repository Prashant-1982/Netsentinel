import { useEffect, useMemo, useState } from "react";
import ReactFlow, { Background, Controls, MiniMap, type Node, type Edge } from "reactflow";
import "reactflow/dist/style.css";
import { Info, Sparkles, Search } from "lucide-react";
import { TopologyNodeComponent } from "../components/TopologyNode";
import { api } from "../services/api";
import type { TopologyData, TopologyNode } from "../types";

const nodeTypes = {
  topologyNode: TopologyNodeComponent,
};

const INFRA_TYPES = new Set(["gateway", "switch", "access_point"]);

type StatusFilter = "all" | "online" | "offline" | "warning" | "incident";

const FILTERS: { key: StatusFilter; label: string }[] = [
  { key: "all", label: "All Devices" },
  { key: "online", label: "Online" },
  { key: "offline", label: "Offline" },
  { key: "warning", label: "Warning" },
  { key: "incident", label: "Has Incident" },
];

/**
 * Simple top-down "org chart" layout: BFS from root node(s) to assign a
 * depth level, then spread each level's nodes evenly in a row. No extra
 * layout library dependency needed for a graph this size.
 */
function layoutNodes(data: TopologyData): { nodes: Node[]; edges: Edge[] } {
  const childrenOf = new Map<string, string[]>();
  const hasParent = new Set<string>();
  for (const edge of data.edges) {
    childrenOf.set(edge.source, [...(childrenOf.get(edge.source) || []), edge.target]);
    hasParent.add(edge.target);
  }

  const roots = data.nodes.filter((n) => !hasParent.has(n.id));
  const levels: string[][] = [];
  const visited = new Set<string>();
  let frontier = roots.map((n) => n.id);

  while (frontier.length > 0) {
    levels.push(frontier);
    frontier.forEach((id) => visited.add(id));
    const next: string[] = [];
    for (const id of frontier) {
      for (const child of childrenOf.get(id) || []) {
        if (!visited.has(child)) next.push(child);
      }
    }
    frontier = next;
  }

  const positions = new Map<string, { x: number; y: number }>();
  const levelHeight = 130;
  // Use tighter spacing when there are only a few nodes so a small graph
  // doesn't get spread unnecessarily wide - this is what was causing
  // devices to appear far from the gateway on small networks.
  const nodeSpacing = data.nodes.length <= 4 ? 130 : data.nodes.length <= 8 ? 160 : 190;

  levels.forEach((levelIds, levelIdx) => {
    const totalWidth = (levelIds.length - 1) * nodeSpacing;
    levelIds.forEach((id, i) => {
      positions.set(id, { x: i * nodeSpacing - totalWidth / 2, y: levelIdx * levelHeight });
    });
  });

  const nodes: Node[] = data.nodes.map((n) => ({
    id: n.id,
    type: "topologyNode",
    position: positions.get(n.id) || { x: 0, y: 0 },
    data: {
      label: n.label,
      node_type: n.node_type,
      status: n.status,
      ip_address: n.ip_address,
      device_id: n.device_id,
      is_simulated: n.is_simulated,
    },
  }));

  const edges: Edge[] = data.edges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    animated: false,
    style: { stroke: e.is_simulated ? "#22d3ee55" : "#334155", strokeDasharray: e.is_simulated ? "4 4" : undefined },
  }));

  return { nodes, edges };
}

/** Which node ids should stay visible given the current search + status/incident filter. */
function computeVisibleIds(
  data: TopologyData,
  filter: StatusFilter,
  search: string,
  incidentDeviceIds: Set<number>
): Set<string> {
  const query = search.trim().toLowerCase();

  const matches = (n: TopologyNode): boolean => {
    if (INFRA_TYPES.has(n.node_type)) return true; // always keep gateway/switch/AP structure visible
    if (query && !n.label.toLowerCase().includes(query) && !(n.ip_address || "").includes(query)) {
      return false;
    }
    if (filter === "all") return true;
    if (filter === "incident") return n.device_id != null && incidentDeviceIds.has(n.device_id);
    return n.status === filter;
  };

  return new Set(data.nodes.filter(matches).map((n) => n.id));
}

export function Topology() {
  const [data, setData] = useState<TopologyData | null>(null);
  const [demoMode, setDemoMode] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [search, setSearch] = useState("");
  const [incidentDeviceIds, setIncidentDeviceIds] = useState<Set<number>>(new Set());

  useEffect(() => {
    api
      .getTopology(demoMode)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load topology"));
  }, [demoMode]);

  useEffect(() => {
    api
      .getIncidents({ status: "open" })
      .then((incidents) => {
        const ids = new Set<number>();
        incidents.forEach((inc) => inc.affected_devices.forEach((d) => ids.add(d.id)));
        setIncidentDeviceIds(ids);
      })
      .catch(() => {
        /* the incident filter just won't highlight anything if this fails - non-critical */
      });
  }, []);

  const { nodes: allNodes, edges: allEdges } = useMemo(
    () => (data ? layoutNodes(data) : { nodes: [], edges: [] }),
    [data]
  );

  const visibleIds = useMemo(
    () => (data ? computeVisibleIds(data, filter, search, incidentDeviceIds) : new Set<string>()),
    [data, filter, search, incidentDeviceIds]
  );

  const nodes = allNodes.filter((n) => visibleIds.has(n.id));
  const edges = allEdges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));

  const deviceNodeCount = data ? data.nodes.filter((n) => !INFRA_TYPES.has(n.node_type)).length : 0;
  const visibleDeviceCount = data
    ? data.nodes.filter((n) => !INFRA_TYPES.has(n.node_type) && visibleIds.has(n.id)).length
    : 0;
  const isFiltering = filter !== "all" || search.trim() !== "";

  return (
    <div className="space-y-5 h-full flex flex-col">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Topology</h1>
          <p className="text-sm text-slate-500">How your discovered devices connect to the network.</p>
        </div>
        <button
          onClick={() => setDemoMode((v) => !v)}
          className={`flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border transition-colors ${
            demoMode
              ? "bg-accent-500/15 text-accent-400 border-accent-500/30"
              : "text-slate-400 border-line/10 hover:bg-line/5"
          }`}
        >
          <Sparkles size={13} />
          {demoMode ? "Showing Demo Topology" : "Show Demo Topology"}
        </button>
      </div>

      <div className="glass-panel p-4 flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="flex items-center gap-2 rounded-xl border border-line/10 bg-base-800/60 px-3 py-2 flex-1">
          <Search size={16} className="text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Find a device by name or IP"
            className="bg-transparent outline-none flex-1 text-sm text-slate-100 placeholder:text-slate-600"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${
                filter === f.key
                  ? "bg-accent-500/15 text-accent-400 border border-accent-500/30"
                  : "text-slate-400 border border-line/5 hover:bg-line/5"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {isFiltering && data && (
        <p className="text-xs text-slate-600">
          Showing {visibleDeviceCount} of {deviceNodeCount} devices matching this filter.
        </p>
      )}

      {error && <div className="glass-panel p-4 text-sm text-status-critical">{error}</div>}

      {data && (
        <div className="glass-panel p-3 flex items-start gap-2 text-xs text-slate-500">
          <Info size={14} className="shrink-0 mt-0.5 text-accent-400" />
          <span>{data.note}</span>
        </div>
      )}

      {data && !data.gateway_detected && !demoMode && (
        <div className="glass-panel p-10 text-center text-sm text-slate-500">
          No real topology to show yet on this system. Try "Show Demo Topology" above to see an
          example layout.
        </div>
      )}

      {data && (data.gateway_detected || demoMode) && deviceNodeCount > 0 && visibleDeviceCount === 0 && (
        <div className="glass-panel p-10 text-center text-sm text-slate-500">
          No devices match this filter. Try clearing the search or switching filters.
        </div>
      )}

      {data && (data.gateway_detected || demoMode) && (visibleDeviceCount > 0 || deviceNodeCount === 0) && (
        <div className="glass-panel flex-1 min-h-[500px] overflow-hidden">
          <ReactFlow
            key={`${filter}-${search}-${demoMode}`}
            nodes={nodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.35, minZoom: 0.5, maxZoom: 1.1 }}
            minZoom={0.3}
            maxZoom={1.5}
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#22d3ee" gap={24} size={1} style={{ opacity: 0.05 }} />
            <Controls showInteractive={false} />
            <MiniMap
              nodeColor="#101827"
              maskColor="rgba(5,10,18,0.7)"
              style={{ backgroundColor: "#0a0f1a" }}
            />
          </ReactFlow>
        </div>
      )}

      <div className="flex items-center gap-4 text-xs text-slate-500">
        <LegendDot color="#34d399" label="Online" />
        <LegendDot color="#fbbf24" label="Warning" />
        <LegendDot color="#f87171" label="Offline" />
        <LegendDot color="#64748b" label="Unknown" />
      </div>
    </div>
  );
}

function LegendDot({ color, label }: { color: string; label: string }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
      {label}
    </span>
  );
}
