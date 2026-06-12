"use client";
import { useState, useRef, useEffect, Suspense } from 'react';
import { Send, Bot, User, Activity, Bell, CheckCircle, Terminal, Download } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useSearchParams } from 'next/navigation';
import { motion, AnimatePresence } from 'framer-motion';
import { API_URL, fetchWithAuth } from '../../lib/config';

function ChatContent() {
    const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am IRIS, your autonomous maintenance wizard. How can I assist you with the plant equipment today?' }
  ]);
  const [isInitialized, setIsInitialized] = useState(false);
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get('query') || '';
  const [input, setInput] = useState(initialQuery);
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(`session-${Math.random().toString(36).substring(7)}`);
  const [notification, setNotification] = useState(null);
  const [isSignedOff, setIsSignedOff] = useState(false);
  const endRef = useRef(null);

  // Load chat history robustly
  useEffect(() => {
    try {
      const saved = localStorage.getItem('iris_chat_history');
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed.length > 1) setMessages(parsed);
      }
    } catch(e) {}
    setIsInitialized(true);
  }, []);

  // Save chat history automatically
  useEffect(() => {
    if (isInitialized && messages.length > 1) {
      localStorage.setItem('iris_chat_history', JSON.stringify(messages));
    }
  }, [messages, isInitialized]);
  
  const generatePDF = (msgIdx) => {
    const element = document.getElementById(`report-${msgIdx}`);
    if (!element) {
      console.error("Could not find the report element to export");
      return;
    }
    
    const opt = {
      margin:       10,
      filename:     `iris_report_${Date.now()}.pdf`,
      image:        { type: 'jpeg', quality: 0.98 },
      html2canvas:  { 
        scale: 2, 
        useCORS: true,
        onclone: (clonedDoc) => {
          const styles = clonedDoc.querySelectorAll('style');
          styles.forEach(s => {
            if (s.innerHTML) {
              // Strip any CSS property that uses oklch/lab functions before html2canvas parses it
              s.innerHTML = s.innerHTML.replace(/[a-zA-Z0-9-]+\s*:[^;}]*(?:oklch|lab|oklab|lch)\([^;}]*(?=;|})/gi, '');
            }
          });
        }
      },
      jsPDF:        { unit: 'mm', format: 'a4', orientation: 'portrait' }
    };
    
    const clone = element.cloneNode(true);
    const container = document.createElement('div');
    container.style.padding = '20px';
    container.style.color = '#000';
    container.style.backgroundColor = '#fff';
    container.style.fontFamily = 'sans-serif';
    
    const header = document.createElement('div');
    header.innerHTML = `
      <div style="border-bottom: 2px solid #e5e7eb; padding-bottom: 10px; margin-bottom: 20px;">
        <h1 style="margin: 0; font-size: 24px; color: #2563eb;">IRIS Systems</h1>
        <p style="margin: 5px 0 0 0; color: #6b7280; font-size: 14px;">Automated Diagnostic & Maintenance Report</p>
      </div>
    `;
    container.appendChild(header);
    
    const allElements = clone.querySelectorAll('*');
    allElements.forEach(el => {
      const className = el.getAttribute('class') || '';
      
      // html2canvas crashes when it encounters Tailwind v4's oklch() colors.
      // We force safe standard hex/rgb inline styles for all colors to bypass this.
      let textColor = '#000000';
      let bgColor = '';
      
      if (className.includes('text-emerald-400')) textColor = '#10b981';
      else if (className.includes('text-blue-400')) textColor = '#3b82f6';
      else if (className.includes('text-amber-400')) textColor = '#f59e0b';
      else if (className.includes('text-red-400')) textColor = '#ef4444';
      else if (className.includes('text-gray-500')) textColor = '#6b7280';
      
      if (className.includes('bg-gray-900') || className.includes('bg-gray-800') || className.includes('bg-gray-700')) {
        bgColor = '#f3f4f6';
      } else if (className.includes('bg-emerald-500/20')) {
        bgColor = '#d1fae5';
      } else if (className.includes('bg-blue-500/20')) {
        bgColor = '#dbeafe';
      } else if (className.includes('bg-red-500/20')) {
        bgColor = '#fee2e2';
      } else if (className.includes('bg-amber-500/20')) {
        bgColor = '#fef3c7';
      }
      
      el.style.color = textColor;
      if (bgColor) el.style.backgroundColor = bgColor;
      el.style.borderColor = '#e5e7eb';
      el.style.boxShadow = 'none';
      
      if (el.tagName && el.tagName.toLowerCase() === 'button') {
        el.style.display = 'none';
      }
    });
    
    container.appendChild(clone);
    
    const footer = document.createElement('div');
    footer.innerHTML = `<div style="margin-top: 50px; font-size: 12px; color: #9ca3af; text-align: center;">Generated by IRIS Autonomous Network on ${new Date().toLocaleString()}</div>`;
    container.appendChild(footer);
    
    const doGenerate = async () => {
      try {
        await window.html2pdf().set(opt).from(container).save();
      } catch (err) {
        console.error("PDF generation error:", err);
        alert("Failed to generate PDF. Check console for details.");
      }
    };
    
    if (window.html2pdf) {
      doGenerate();
    } else {
      const script = document.createElement('script');
      script.src = "https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js";
      script.onload = doGenerate;
      script.onerror = () => alert("Failed to load PDF library. Check your network.");
      document.head.appendChild(script);
    }
  };

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
    
    const lastMsg = messages[messages.length - 1];
    if (lastMsg && lastMsg.role === 'assistant' && lastMsg.details?.optimizer?.execution_summary) {
      setIsSignedOff(false);
      setNotification(lastMsg.details.optimizer.execution_summary);
      setTimeout(() => setNotification(null), 15000);
    }
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const query = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: query }]);
    setIsLoading(true);

    const equipmentId = searchParams.get('equipment_id');
    
    setMessages(prev => [...prev, { role: 'assistant', content: '', thoughts: [] }]);

    try {
      const res = await fetchWithAuth(`${API_URL}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          query: query, 
          equipment_context: equipmentId ? { equipment_id: equipmentId } : {}, 
          session_id: sessionId 
        })
      });
      
      setIsLoading(false);
      
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n\n');
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.replace('data: ', '');
            try {
              const data = JSON.parse(dataStr);
              if (data.type === 'thought') {
                setMessages(prev => {
                  const newMsgs = [...prev];
                  const lastMsg = { ...newMsgs[newMsgs.length - 1] };
                  lastMsg.thoughts = [...(lastMsg.thoughts || []), { agent: data.agent, message: data.message }];
                  newMsgs[newMsgs.length - 1] = lastMsg;
                  return newMsgs;
                });
              } else if (data.type === 'result') {
                setMessages(prev => {
                  const newMsgs = [...prev];
                  const lastMsg = { ...newMsgs[newMsgs.length - 1] };
                  lastMsg.content = data.data.message;
                  lastMsg.details = data.data;
                  newMsgs[newMsgs.length - 1] = lastMsg;
                  return newMsgs;
                });
              }
            } catch (e) {}
          }
        }
      }
    } catch (error) {
      setMessages(prev => {
        const newMsgs = [...prev];
        newMsgs[newMsgs.length - 1].content = 'Error connecting to the intelligence engine. Please ensure the backend is running.';
        return newMsgs;
      });
      setIsLoading(false);
    }
  };

  return (
    <div className="h-[calc(100vh-2rem)] flex flex-col p-4 relative">
      <AnimatePresence>
        {notification && (
          <motion.div 
            initial={{ opacity: 0, x: 100, y: -20 }}
            animate={{ opacity: 1, x: 0, y: 0 }}
            exit={{ opacity: 0, x: 100, scale: 0.9 }}
            className="absolute top-4 right-4 z-50 w-80 bg-gray-900/95 backdrop-blur-xl border border-gray-700/80 rounded-2xl shadow-2xl overflow-hidden"
          >
            <div className="bg-emerald-500/10 border-b border-emerald-500/20 px-4 py-3 flex items-center justify-between">
               <div className="flex items-center space-x-2 text-emerald-400">
                  <Bell className="w-4 h-4 animate-bounce" />
                  <span className="text-[10px] font-bold uppercase tracking-wider">Manager Alert</span>
               </div>
               <span className="text-[10px] text-gray-500">Just Now</span>
            </div>
            <div className="p-4 flex space-x-3 items-start">
               <div className="bg-emerald-500/20 p-2 rounded-full mt-1 shrink-0">
                 <CheckCircle className="w-4 h-4 text-emerald-400" />
               </div>
               <div className="text-sm text-gray-300 leading-relaxed">
                 <span className="font-semibold text-white block mb-1">IRIS Autonomous Action</span>
                 {notification}
               </div>
            </div>
            <div className="px-4 py-3 bg-gray-800/50 flex space-x-2">
               {isSignedOff ? (
                 <button disabled className="flex-1 bg-emerald-600 text-white text-xs font-semibold py-2 rounded-lg flex items-center justify-center space-x-1 shadow-inner opacity-90 transition-all">
                   <CheckCircle className="w-4 h-4" /> <span>Approved ✓</span>
                 </button>
               ) : (
                 <button onClick={() => {
                   setIsSignedOff(true);
                   setTimeout(() => setNotification(null), 1500);
                 }} className="flex-1 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold py-2 rounded-lg transition-colors shadow-md">Sign Off</button>
               )}
               <button onClick={() => setNotification(null)} className="flex-1 bg-gray-700 hover:bg-gray-600 text-gray-300 text-xs font-semibold py-2 rounded-lg transition-colors">Review</button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <header className="mb-6 flex justify-between items-end">
        <div>
          <h2 className="text-3xl font-bold text-white tracking-tight glow-text">AI Maintenance Wizard</h2>
          <p className="text-gray-400 mt-1">Multi-agent diagnostic and advisory system</p>
        </div>
      </header>

      <div className="flex-1 glass-panel-premium flex flex-col overflow-hidden shadow-[0_0_40px_rgba(59,130,246,0.1)]">
        <div className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`flex max-w-[85%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                <div className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${msg.role === 'user' ? 'bg-blue-600 ml-4 shadow-[0_0_15px_rgba(37,99,235,0.4)]' : 'bg-emerald-600 mr-4 shadow-[0_0_15px_rgba(5,150,105,0.4)]'}`}>
                  {msg.role === 'user' ? <User className="w-5 h-5 text-white" /> : <Bot className="w-5 h-5 text-white" />}
                </div>
                <div className={`p-4 rounded-2xl ${msg.role === 'user' ? 'bg-gradient-to-br from-blue-600 to-blue-700 text-white rounded-tr-none shadow-md' : 'bg-gray-800/80 backdrop-blur-md border border-gray-700 text-gray-100 rounded-tl-none shadow-lg'}`}>
                  {msg.role === 'user' ? (
                    <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                  ) : (
                    <>
                      {msg.thoughts && msg.thoughts.length > 0 && !msg.content && (
                        <div className="mb-4 bg-gray-950 rounded-lg p-3 border border-gray-800 font-mono text-xs shadow-inner overflow-hidden w-[400px] md:w-[600px] max-w-full">
                          <div className="flex items-center space-x-2 text-gray-500 mb-2 border-b border-gray-800 pb-2">
                            <Terminal className="w-3 h-3" />
                            <span>IRIS Agent Network Terminal</span>
                          </div>
                          {msg.thoughts.map((t, i) => (
                            <div key={i} className="mb-1 leading-relaxed">
                              <span className="text-emerald-500">[{t.agent}]</span> <span className="text-gray-400">{t.message}</span>
                            </div>
                          ))}
                          <div className="animate-pulse text-gray-500 mt-2">_</div>
                        </div>
                      )}
                      {msg.content && (
                        <div id={`report-${idx}`} className="w-full">
                          <div className="text-sm leading-relaxed space-y-2 p-2">
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                          </div>
                          
                          {msg.details && msg.details.diagnosis && (
                            <div className="mt-4 p-4 bg-gray-900/80 rounded-xl border border-gray-700/80 text-sm shadow-inner">
                              <div className="flex items-center space-x-2 font-semibold text-emerald-400 mb-2">
                                <Activity className="w-4 h-4" />
                                <span>Diagnosis ({msg.details.diagnosis.confidence}% Confidence)</span>
                              </div>
                              <div className="space-y-1 mt-3">
                                <div><span className="text-gray-500 uppercase text-[10px] font-bold tracking-wider">Fault</span><br/>{msg.details.diagnosis.primary_fault}</div>
                                <div className="pt-2"><span className="text-gray-500 uppercase text-[10px] font-bold tracking-wider">Root Cause</span><br/>{msg.details.diagnosis.root_cause}</div>
                              </div>
                            </div>
                          )}
                          
                          {msg.details && msg.details.plan && (
                            <div className="mt-4 p-4 bg-gray-900/80 rounded-xl border border-gray-700/80 text-sm shadow-inner">
                              <div className="flex items-center space-x-2 font-semibold text-blue-400 mb-2">
                                <Bot className="w-4 h-4" />
                                <span>Maintenance Plan - <span className={msg.details.plan.urgency?.includes("Immediate") ? "text-red-400" : "text-amber-400"}>{msg.details.plan.urgency}</span></span>
                              </div>
                              <ul className="list-disc pl-5 space-y-1 mt-3">
                                {msg.details.plan.maintenance_plan?.map((step, i) => (
                                   <li key={i} className="text-gray-300">{step}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}
                    </>
                  )}
                  
                  {msg.role === 'assistant' && msg.content && (
                    <button 
                      suppressHydrationWarning
                      onClick={() => generatePDF(idx)}
                      className="mt-6 flex items-center space-x-2 bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 px-4 py-2 rounded-lg transition-colors border border-blue-500/30 text-xs font-semibold shadow-sm w-max"
                    >
                      <Download className="w-4 h-4" />
                      <span>Download PDF Report</span>
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
          {messages.length === 1 && (
            <div className="flex flex-wrap gap-2 ml-14">
              {['Diagnose HSM-FM-003', 'Show bearing SOP', 'Predict RUL for BF-BLWR-001'].map(chip => (
                <button
                  key={chip}
                  suppressHydrationWarning
                  onClick={() => setInput(chip)}
                  className="text-xs bg-gray-800 border border-gray-700 hover:bg-gray-700 hover:border-gray-600 text-gray-300 px-3 py-1.5 rounded-full transition-colors shadow-sm"
                >
                  {chip}
                </button>
              ))}
            </div>
          )}
          {isLoading && (
            <div className="flex justify-start">
              <div className="flex flex-row">
                <div className="w-10 h-10 rounded-full bg-emerald-600 mr-4 shadow-[0_0_15px_rgba(5,150,105,0.4)] flex items-center justify-center shrink-0">
                  <Bot className="w-5 h-5 text-white" />
                </div>
                <div className="p-4 rounded-2xl bg-gray-800/80 backdrop-blur-md border border-gray-700 text-gray-100 rounded-tl-none shadow-lg flex items-center space-x-3">
                  <Activity className="w-5 h-5 animate-spin text-emerald-400" />
                  <span className="text-gray-400 text-sm font-medium animate-pulse">Orchestrating AI agents...</span>
                </div>
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        <div className="p-4 bg-gray-900/80 border-t border-gray-700/50 backdrop-blur-xl">
          <form onSubmit={handleSend} className="relative max-w-4xl mx-auto">
            <input 
              type="text" 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              suppressHydrationWarning={true}
              placeholder="Ask about equipment status, diagnose a fault, or request an SOP..."
              className="w-full bg-gray-800 border border-gray-700 text-white rounded-xl py-4 pl-5 pr-14 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all shadow-inner placeholder-gray-500"
            />
            <button 
              suppressHydrationWarning
              type="submit" 
              disabled={!input.trim() || isLoading}
              className="absolute right-2 top-2 bottom-2 bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-500 hover:to-blue-400 text-white rounded-lg px-4 flex items-center justify-center transition-all shadow-md disabled:opacity-50"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

export default function ChatInterface() {
  return (
    <Suspense fallback={<div className="p-8 text-white">Loading interface...</div>}>
      <ChatContent />
    </Suspense>
  );
}
