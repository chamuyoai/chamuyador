import dagre from "@dagrejs/dagre";
import { Position, type Edge, type Node } from "@xyflow/react";

export function layoutDagreGraph(
  nodes: Node[],
  edges: Edge[],
  options: { direction?: "LR" | "TB"; ranksep?: number; nodesep?: number; defaultWidth?: number; defaultHeight?: number } = {}
): { nodes: Node[]; edges: Edge[] } {
  const {
    direction = "LR",
    ranksep = 88,
    nodesep = 34,
    defaultWidth = 220,
    defaultHeight = 84,
  } = options;

  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: direction, ranksep, nodesep, marginx: 24, marginy: 24 });

  for (const n of nodes) {
    const w = typeof n.style?.width === "number" ? n.style.width : defaultWidth;
    const h = typeof n.style?.height === "number" ? n.style.height : defaultHeight;
    g.setNode(n.id, { width: w, height: h });
  }
  for (const e of edges) {
    g.setEdge(e.source, e.target);
  }

  dagre.layout(g);

  const isHorizontal = direction === "LR";
  const layoutedNodes = nodes.map((n) => {
    const pos = g.node(n.id);
    const w = typeof n.style?.width === "number" ? n.style.width : defaultWidth;
    const h = typeof n.style?.height === "number" ? n.style.height : defaultHeight;
    return {
      ...n,
      sourcePosition: isHorizontal ? Position.Right : Position.Bottom,
      targetPosition: isHorizontal ? Position.Left : Position.Top,
      position: {
        x: pos.x - w / 2,
        y: pos.y - h / 2,
      },
    };
  });

  return { nodes: layoutedNodes, edges };
}
