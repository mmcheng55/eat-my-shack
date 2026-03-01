import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronRight, ChevronDown, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";

// ── Neo4j JSON Format Interfaces ──
interface Neo4jNode {
  identity: string | number;
  labels: string[];
  properties: {
    name?: string;
    title?: string;
    content?: string;
    level?: number;
    [key: string]: unknown;
  };
}

interface Neo4jRelationship {
  identity: string | number;
  start: string | number;
  end: string | number;
  type: string;
  properties?: Record<string, unknown>;
}

export interface Neo4jMindmapData {
  nodes: Neo4jNode[];
  relationships: Neo4jRelationship[];
}

// ── Internal Tree Structure ──
interface MindmapNode {
  id: string;
  title: string;
  level: number;
  children: MindmapNode[];
  properties?: Record<string, unknown>;
}

// ── Convert Neo4j data to tree structure ──
function convertNeo4jToTree(data: Neo4jMindmapData): MindmapNode[] {
  const nodeMap = new Map<string | number, MindmapNode>();
  const childrenMap = new Map<string | number, (string | number)[]>();

  // Create nodes
  data.nodes.forEach((neo4jNode) => {
    const node: MindmapNode = {
      id: String(neo4jNode.identity),
      title: neo4jNode.properties.name || neo4jNode.properties.title || "Untitled",
      level: neo4jNode.properties.level || 0,
      children: [],
      properties: {
        ...neo4jNode.properties,
        labels: neo4jNode.labels, // Preserve labels for checking "wrong concepts"
      },
    };
    nodeMap.set(neo4jNode.identity, node);
  });

  // Build relationships
  data.relationships.forEach((rel) => {
    if (!childrenMap.has(rel.start)) {
      childrenMap.set(rel.start, []);
    }
    childrenMap.get(rel.start)!.push(rel.end);
  });

  // Build tree structure
  const roots: MindmapNode[] = [];
  const processed = new Set<string | number>();

  data.nodes.forEach((neo4jNode) => {
    const node = nodeMap.get(neo4jNode.identity);
    if (!node) return;

    const childIds = childrenMap.get(neo4jNode.identity) || [];
    node.children = childIds
      .map((childId) => nodeMap.get(childId))
      .filter((child): child is MindmapNode => child !== undefined);

    // If node has no parent, it's a root
    const isRoot = !data.relationships.some((rel) => rel.end === neo4jNode.identity);
    if (isRoot && !processed.has(neo4jNode.identity)) {
      roots.push(node);
      processed.add(neo4jNode.identity);
    }
  });

  return roots;
}

// ── Convert markdown to Neo4j format (for demo data) ──
export function convertMarkdownToNeo4j(markdown: string): Neo4jMindmapData {
  const lines = markdown.split("\n").filter((l) => l.trim());
  const nodes: Neo4jNode[] = [];
  const relationships: Neo4jRelationship[] = [];
  const stack: { id: number; level: number }[] = [];
  let nodeId = 0;

  lines.forEach((line) => {
    const headingMatch = line.match(/^(#{1,6})\s+(.+)/);
    const listMatch = line.match(/^-\s+(.+)/);

    if (headingMatch) {
      const level = headingMatch[1].length;
      const title = headingMatch[2];
      const id = nodeId++;

      nodes.push({
        identity: id,
        labels: ["Topic"],
        properties: {
          name: title,
          title: title,
          level: level,
        },
      });

      // Pop stack until we find parent
      while (stack.length > 0 && stack[stack.length - 1].level >= level) {
        stack.pop();
      }

      // Create relationship with parent
      if (stack.length > 0) {
        relationships.push({
          identity: relationships.length,
          start: stack[stack.length - 1].id,
          end: id,
          type: "HAS_SUBTOPIC",
        });
      }

      stack.push({ id, level });
    } else if (listMatch && stack.length > 0) {
      const title = listMatch[1];
      const id = nodeId++;

      nodes.push({
        identity: id,
        labels: ["Item"],
        properties: {
          name: title,
          title: title,
          level: 99, // Leaf level
        },
      });

      relationships.push({
        identity: relationships.length,
        start: stack[stack.length - 1].id,
        end: id,
        type: "CONTAINS",
      });
    }
  });

  return { nodes, relationships };
}

// ── Tree Node Component ──
interface TreeNodeProps {
  node: MindmapNode;
  depth?: number;
  onNodeClick?: (node: MindmapNode) => void;
  selectedNodeId?: string;
}

function TreeNode({ node, depth = 0, onNodeClick, selectedNodeId }: TreeNodeProps) {
  const [open, setOpen] = useState(depth < 2);
  const hasChildren = node.children.length > 0;
  const isLeaf = node.level === 99;
  const isSelected = selectedNodeId === node.id;

  // Check if node has "wrong concepts" label
  const hasWrongConcepts = node.properties?.labels &&
    Array.isArray(node.properties.labels) &&
    node.properties.labels.includes("wrong concepts");

  const handleClick = () => {
    if (hasChildren) {
      setOpen(!open);
    }
    onNodeClick?.(node);
  };

  return (
    <div className={depth > 0 ? "ml-4 border-l border-border pl-4" : ""}>
      <button
        onClick={handleClick}
        style={hasWrongConcepts ? {
          borderWidth: '2px',
          borderColor: '#f59e0b',
          borderStyle: 'solid'
        } : undefined}
        className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left transition-colors ${
          hasWrongConcepts
            ? "bg-card hover:bg-muted shadow-sm"
            : isSelected
            ? "bg-primary/20 border border-primary"
            : "hover:bg-muted"
        } ${isLeaf ? "cursor-default" : "cursor-pointer"}`}
      >
        {hasChildren ? (
          open ? (
            <ChevronDown className="h-4 w-4 shrink-0 text-primary" />
          ) : (
            <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
          )
        ) : (
          <div className="h-2 w-2 shrink-0 rounded-full bg-primary ml-1 mr-1" />
        )}
        <span
          className={
            depth === 0
              ? "text-base font-bold text-foreground"
              : isLeaf
              ? "text-sm text-muted-foreground"
              : "text-sm font-medium text-foreground"
          }
        >
          {node.title}
        </span>
      </button>
      {open && hasChildren && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          transition={{ duration: 0.2 }}
        >
          {node.children.map((child) => (
            <TreeNode
              key={child.id}
              node={child}
              depth={depth + 1}
              onNodeClick={onNodeClick}
              selectedNodeId={selectedNodeId}
            />
          ))}
        </motion.div>
      )}
    </div>
  );
}

// ── Interactive Canvas Component ──
interface CanvasNode {
  id: string;
  x: number;
  y: number;
  node: MindmapNode;
  width?: number;
  height?: number;
}

function InteractiveMindmapCanvas({ tree }: { tree: MindmapNode[] }) {
  const canvasRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [canvasNodes, setCanvasNodes] = useState<CanvasNode[]>([]);
  const nodeRefs = useRef<Map<string, HTMLDivElement>>(new Map());
  const [, forceUpdate] = useState({});

  // Layout algorithm - hierarchical tree layout
  useEffect(() => {
    const layoutNodes: CanvasNode[] = [];
    const levelWidth = new Map<number, number>();

    function layoutTree(nodes: MindmapNode[], level: number, startX: number, startY: number) {
      const levelY = level * 180; // Increased from 120 to 180 for more vertical spacing
      const nodeSpacing = 300; // Increased from 200 to 300 for more horizontal spacing

      nodes.forEach((node) => {
        const currentWidth = levelWidth.get(level) || 0;
        const x = startX + currentWidth * nodeSpacing;
        const y = levelY;

        layoutNodes.push({ id: node.id, x, y, node });
        levelWidth.set(level, currentWidth + 1);

        if (node.children.length > 0) {
          layoutTree(node.children, level + 1, x - (node.children.length - 1) * 80, startY); // Increased from 50 to 80
        }
      });
    }

    layoutTree(tree, 0, 400, 50);
    setCanvasNodes(layoutNodes);

    // Force re-render after a short delay to allow nodes to mount and measure
    setTimeout(() => forceUpdate({}), 100);
  }, [tree]);

  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    const delta = e.deltaY * -0.001;
    const newScale = Math.min(Math.max(0.5, scale + delta), 2);
    setScale(newScale);
  };

  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button === 0) {
      setIsDragging(true);
      setDragStart({ x: e.clientX - position.x, y: e.clientY - position.y });
    }
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isDragging) {
      setPosition({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y,
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleZoomIn = () => {
    setScale(Math.min(scale + 0.2, 2));
  };

  const handleZoomOut = () => {
    setScale(Math.max(scale - 0.2, 0.5));
  };

  const handleReset = () => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
    setSelectedNode(null);
  };

  return (
    <div className="relative h-[600px] w-full rounded-xl border border-border bg-card overflow-hidden">
      {/* Controls */}
      <div className="absolute top-4 right-4 z-10 flex gap-2">
        <Button variant="outline" size="sm" onClick={handleZoomIn}>
          <ZoomIn className="h-4 w-4" />
        </Button>
        <Button variant="outline" size="sm" onClick={handleZoomOut}>
          <ZoomOut className="h-4 w-4" />
        </Button>
        <Button variant="outline" size="sm" onClick={handleReset}>
          <RotateCcw className="h-4 w-4" />
        </Button>
      </div>

      {/* Canvas */}
      <div
        ref={canvasRef}
        className={`h-full w-full ${isDragging ? "cursor-grabbing" : "cursor-grab"}`}
        onWheel={handleWheel}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        <div
          style={{
            transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
            transformOrigin: "0 0",
            transition: isDragging ? "none" : "transform 0.2s ease-out",
          }}
          className="relative"
        >
          {/* Draw connections */}
          <svg className="absolute inset-0 pointer-events-none" style={{ width: "2000px", height: "2000px" }}>
            {canvasNodes.map((node) =>
              node.node.children.map((child) => {
                const childNode = canvasNodes.find((n) => n.id === child.id);
                if (!childNode) return null;

                // Get actual node dimensions from refs or use defaults
                const parentEl = nodeRefs.current.get(node.id);
                const childEl = nodeRefs.current.get(childNode.id);

                const parentWidth = parentEl?.offsetWidth || 150;
                const parentHeight = parentEl?.offsetHeight || 40;
                const childWidth = childEl?.offsetWidth || 150;
                const childHeight = childEl?.offsetHeight || 40;

                // Calculate center points
                const x1 = node.x + parentWidth / 2;
                const y1 = node.y + parentHeight / 2;
                const x2 = childNode.x + childWidth / 2;
                const y2 = childNode.y + childHeight / 2;

                return (
                  <line
                    key={`${node.id}-${child.id}`}
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    stroke="hsl(var(--border))"
                    strokeWidth="2"
                  />
                );
              })
            )}
          </svg>

          {/* Draw nodes */}
          {canvasNodes.map((canvasNode) => {
            const hasWrongConcepts = canvasNode.node.properties?.labels &&
              Array.isArray(canvasNode.node.properties.labels) &&
              canvasNode.node.properties.labels.includes("wrong concepts");

            return (
              <motion.div
                key={canvasNode.id}
                ref={(el) => {
                  if (el) {
                    nodeRefs.current.set(canvasNode.id, el);
                  }
                }}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                style={{
                  position: "absolute",
                  left: canvasNode.x,
                  top: canvasNode.y,
                  ...(hasWrongConcepts ? {
                    borderWidth: '2px',
                    borderColor: '#f59e0b',
                    borderStyle: 'solid',
                  } : {})
                }}
                className={`px-4 py-2 rounded-lg text-sm font-medium cursor-pointer transition-all ${
                  hasWrongConcepts
                    ? "bg-card hover:shadow-lg shadow-amber-500/20"
                    : selectedNode === canvasNode.id
                    ? "border-2 border-primary shadow-lg scale-110 bg-primary/10"
                    : "border-2 border-border hover:border-primary/50 hover:shadow-md bg-card"
                }`}
                onClick={(e) => {
                  e.stopPropagation();
                  setSelectedNode(canvasNode.id);
                }}
              >
                {canvasNode.node.title}
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Node Info Panel */}
      <AnimatePresence>
        {selectedNode && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className="absolute bottom-4 left-4 right-4 bg-card border border-border rounded-lg p-4 shadow-lg"
          >
            <div className="flex items-start justify-between">
              <div>
                <h4 className="font-semibold text-foreground">
                  {canvasNodes.find((n) => n.id === selectedNode)?.node.title}
                </h4>
                <p className="text-sm text-muted-foreground mt-1">
                  Level {canvasNodes.find((n) => n.id === selectedNode)?.node.level}
                </p>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setSelectedNode(null)}>
                ×
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ── Main Mindmap Viewer Component ──
interface MindmapViewerProps {
  data?: Neo4jMindmapData;
  markdown?: string;
}

export default function MindmapViewer({ data, markdown }: MindmapViewerProps) {
  const [viewMode, setViewMode] = useState<"tree" | "canvas">("tree");
  const [selectedNode, setSelectedNode] = useState<string | undefined>();
  const [tree, setTree] = useState<MindmapNode[]>([]);

  useEffect(() => {
    if (data) {
      setTree(convertNeo4jToTree(data));
    } else if (markdown) {
      const neo4jData = convertMarkdownToNeo4j(markdown);
      setTree(convertNeo4jToTree(neo4jData));
    }
  }, [data, markdown]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-foreground">Course Mindmap</h2>
          <p className="text-muted-foreground">
            {viewMode === "tree"
              ? "Your AI-generated course structure. Click nodes to expand."
              : "Interactive mindmap view. Drag to pan, scroll to zoom."}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant={viewMode === "tree" ? "default" : "outline"}
            size="sm"
            onClick={() => setViewMode("tree")}
          >
            Tree View
          </Button>
          <Button
            variant={viewMode === "canvas" ? "default" : "outline"}
            size="sm"
            onClick={() => setViewMode("canvas")}
          >
            Interactive View
          </Button>
        </div>
      </div>

      {viewMode === "tree" ? (
        <div className="rounded-xl border border-border bg-card p-6">
          {tree.length > 0 ? (
            tree.map((node) => (
              <TreeNode
                key={node.id}
                node={node}
                onNodeClick={(node) => setSelectedNode(node.id)}
                selectedNodeId={selectedNode}
              />
            ))
          ) : (
            <p className="text-center text-muted-foreground py-8">No mindmap data available</p>
          )}
        </div>
      ) : (
        <InteractiveMindmapCanvas tree={tree} />
      )}
    </div>
  );
}

