"use client";

import React, { useState, useEffect } from "react";
import { AgentStepTrace } from "../lib/types";
import { fetchHealth } from "../lib/api";
import { Activity, X, CheckCircle2, Clock, ShieldCheck, Server } from "lucide-react";

interface AgentTraceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  traces: AgentStepTrace[];
}

export function AgentTraceDrawer({ isOpen, onClose, traces }: AgentTraceDrawerProps) {
  const [providers, setProviders] = useState<Record<string, boolean>>({
    bookmyshow: true,
    district: true,
    simulator: true,
  });

  useEffect(() => {
    if (isOpen) {
      fetchHealth()
        .then((h) => setProviders(h.providers))
        .catch(() => {});
    }
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
      <div className="relative h-full w-full max-w-md border-l border-cinema-700 bg-cinema-900 p-6 shadow-2xl overflow-y-auto animate-in slide-in-from-right duration-300">
        {/* Drawer Header */}
        <div className="flex items-center justify-between border-b border-cinema-800 pb-4">
          <div className="flex items-center space-x-2 text-cinema-gold">
            <Activity className="h-5 w-5" />
            <h2 className="text-base font-bold text-white">Agent Execution Traces</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-full p-1.5 text-slate-400 hover:bg-cinema-800 hover:text-white transition"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Live Provider Health Matrix */}
        <div className="mt-5 rounded-2xl border border-cinema-800 bg-cinema-850 p-4">
          <div className="flex items-center space-x-2 text-xs font-bold uppercase tracking-wider text-slate-300 mb-2">
            <Server className="h-3.5 w-3.5 text-cinema-gold" />
            <span>Active Provider Health Matrix</span>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            {Object.entries(providers).map(([p, isHealthy]) => (
              <div key={p} className="rounded-xl border border-cinema-800 bg-cinema-900/80 p-2">
                <span className="block font-semibold capitalize text-white text-[11px]">{p}</span>
                <span className={`inline-block mt-1 text-[10px] font-bold ${isHealthy ? "text-emerald-400" : "text-rose-400"}`}>
                  {isHealthy ? "ONLINE ✓" : "OFFLINE"}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Agent Execution Steps */}
        <div className="mt-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Execution Timeline ({traces.length} steps)
            </h3>
            <span className="text-[11px] text-slate-500 font-mono">LangGraph State Machine</span>
          </div>

          {traces.length === 0 ? (
            <div className="rounded-2xl border border-cinema-800 bg-cinema-950/60 p-8 text-center text-xs text-slate-500">
              No recent agent traces. Send a chat request to inspect real-time agent execution!
            </div>
          ) : (
            <div className="space-y-3">
              {traces.map((trace, idx) => (
                <div
                  key={idx}
                  className="rounded-2xl border border-cinema-800 bg-cinema-950/90 p-3.5 text-xs transition hover:border-cinema-gold/40"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white text-xs">{trace.agent_name}</span>
                    <span className="flex items-center space-x-1 font-mono text-[11px] text-cinema-gold">
                      <Clock className="h-3 w-3" />
                      <span>{trace.duration_ms} ms</span>
                    </span>
                  </div>

                  <div className="mt-1 flex items-center space-x-2 text-[11px] text-slate-400">
                    <span className="rounded bg-cinema-850 px-1.5 py-0.5 font-mono text-[10px] text-slate-300 border border-cinema-800">
                      action: {trace.action}
                    </span>
                    <span className="text-emerald-400 font-medium capitalize">
                      • {trace.status}
                    </span>
                  </div>

                  {trace.details && Object.keys(trace.details).length > 0 && (
                    <div className="mt-2.5 rounded-lg bg-cinema-900/90 p-2 font-mono text-[10px] text-slate-300 border border-cinema-800/80 overflow-x-auto max-h-28">
                      <pre className="whitespace-pre-wrap">
                        {JSON.stringify(trace.details, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
