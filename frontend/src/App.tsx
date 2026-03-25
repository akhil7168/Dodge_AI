import { useState } from 'react';
import ReactFlow, { Background, Controls, MarkerType } from 'reactflow';
import type { Edge, Node } from 'reactflow';
import 'reactflow/dist/style.css';
import { Send, Menu, Loader2 } from 'lucide-react';

export default function App() {
  const [messages, setMessages] = useState<{ role: string; content: string; cypher?: string }[]>([
    { role: 'assistant', content: 'Hello! I am connected to the Graph Database. Ask me questions about orders, deliveries, or products!' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  
  // React flow state
  const [nodes, setNodes] = useState<Node[]>([]);
  const [edges, setEdges] = useState<Edge[]>([]);

  // Function to process tabular data into graph nodes and edges
  const processGraphData = (data: any[]) => {
    if (!data || data.length === 0) return;
    const newNodes: Record<string, Node> = {};
    const newEdges: Edge[] = [];

    let x = 100;
    let y = 100;

    data.forEach((row: any, i: number) => {
      const keys = Object.keys(row);
      let prevNodeId: string | null = null;
      
      keys.forEach((key, j) => {
        const val = row[key];
        if (!val) return;
        
        let nodeId = '';
        let label = '';
        let color = '#fff';

        if (key.toLowerCase().includes('order')) { nodeId = `SO_${val}`; label = `Order ${val}`; color = '#bfdbfe'; }
        else if (key.toLowerCase().includes('delivery')) { nodeId = `DEL_${val}`; label = `Delivery ${val}`; color = '#bbf7d0'; }
        else if (key.toLowerCase().includes('billing')) { nodeId = `BILL_${val}`; label = `Billing ${val}`; color = '#fef08a'; }
        else if (key.toLowerCase().includes('product') || key.toLowerCase().includes('material')) { nodeId = `PROD_${val}`; label = `Product ${val}`; color = '#fbcfe8'; }
        else if (key.toLowerCase().includes('customer')) { nodeId = `CUST_${val}`; label = `Customer ${val}`; color = '#e9d5ff'; }
        else {
          if (typeof val === 'string' && val.startsWith('{') && val.includes('_label')) {
            try {
              const obj = JSON.parse(val.replace(/'/g, '"'));
              nodeId = `${obj._label}_${Object.values(obj)[0] || Math.random()}`;
              label = `${obj._label}`;
              color = '#e2e8f0';
            } catch(e: any) {}
          } else {
             nodeId = `VAL_${val}`; label = `${val}`; color = '#f1f5f9';
          }
        }

        if (!newNodes[nodeId]) {
          newNodes[nodeId] = {
            id: nodeId,
            position: { x: x + (j * 200), y: y + (i * 120) },
            data: { label },
            style: { background: color, border: '1px solid #94a3b8', borderRadius: '8px', padding: '10px', fontSize: '12px' }
          };
        }

        if (prevNodeId && prevNodeId !== nodeId) {
          newEdges.push({
            id: `e_${prevNodeId}_${nodeId}_${i}`,
            source: prevNodeId,
            target: nodeId,
            animated: true,
            markerEnd: { type: MarkerType.ArrowClosed, color: '#64748b' },
            style: { stroke: '#64748b' }
          });
        }
        prevNodeId = nodeId;
      });
    });

    setNodes(Object.values(newNodes));
    setEdges(newEdges);
  };

  const handleSend = async () => {
    if (!input.trim()) return;
    const userMsg = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setLoading(true);

    try {
      const res = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: userMsg })
      });
      const data = await res.json();
      
      let replyContent = data.message || 'Error occurred';
      if (data.type === 'table' && data.data && data.data.length > 0) {
        replyContent += `\n\nFound ${data.data.length} records.`;
        processGraphData(data.data);
      } else if (data.type === 'table') {
        replyContent += `\n\nNo records found.`;
      }

      setMessages(prev => [...prev, { role: 'assistant', content: replyContent, cypher: data.cypher }]);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Connection error to backend.' }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col md:flex-row h-screen bg-slate-50 text-slate-800 font-sans overflow-hidden">
      {/* Left Pane: Graph Visualization */}
      <div className="flex-1 relative bg-white border-r border-slate-200">
        <div className="absolute top-4 left-4 z-10 bg-white/90 p-2 rounded shadow text-sm font-semibold border border-slate-100">
          Context Graph View
        </div>
        <ReactFlow nodes={nodes} edges={edges} fitView>
          <Background color="#cbd5e1" gap={16} />
          <Controls />
        </ReactFlow>
      </div>

      {/* Right Pane: Chat Interface */}
      <div className="w-full md:w-[450px] flex flex-col bg-white shadow-2xl z-20 h-full">
        <div className="h-16 flex items-center px-4 border-b border-slate-100 bg-slate-50 shadow-sm z-10">
          <Menu className="w-5 h-5 mr-3 text-slate-500" />
          <h1 className="font-semibold text-slate-700">Enterprise Context Assistant</h1>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-6 scroll-smooth">
          {messages.map((m, i) => (
            <div key={i} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`px-4 py-3 rounded-2xl max-w-[85%] shadow-sm ${m.role === 'user' ? 'bg-indigo-600 text-white rounded-br-sm' : 'bg-slate-100 text-slate-800 rounded-bl-sm border border-slate-200'}`}>
                <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.content}</p>
              </div>
              {m.cypher && (
                <div className="mt-2 bg-slate-800 text-green-400 text-xs p-3 rounded-xl w-full max-w-[95%] overflow-x-auto shadow-inner border border-slate-700">
                  <div className="text-[10px] text-slate-400 uppercase tracking-wider mb-1 font-semibold">Generated Cypher</div>
                  <code>{m.cypher}</code>
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="flex items-start">
              <div className="bg-slate-100 border border-slate-200 text-slate-800 rounded-2xl rounded-bl-sm px-4 py-3 flex items-center space-x-3 shadow-sm">
                <Loader2 className="w-4 h-4 animate-spin text-indigo-500" />
                <span className="text-sm font-medium text-slate-600">Querying context graph...</span>
              </div>
            </div>
          )}
        </div>

        <div className="p-4 bg-white border-t border-slate-200 shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">
          <div className="flex items-center bg-slate-50 rounded-full border border-slate-300 px-4 py-2 focus-within:ring-2 focus-within:ring-indigo-500 focus-within:border-transparent transition-all shadow-inner">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Ask about orders, flows, products..."
              className="flex-1 bg-transparent border-none outline-none text-sm placeholder-slate-400"
            />
            <button onClick={handleSend} disabled={loading || !input.trim()} className="ml-2 text-white bg-indigo-600 disabled:bg-slate-300 p-2 rounded-full transition-colors shadow-sm hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500">
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
