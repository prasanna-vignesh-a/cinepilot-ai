"use client";

import React, { useState, useRef, useEffect } from "react";
import { Send, Sparkles, CheckCircle2, ChevronRight, Armchair, Ticket } from "lucide-react";
import { ChatResponse, ShowRecommendation } from "../lib/types";

interface Message {
  id: string;
  sender: "user" | "assistant";
  text: string;
  recommendations?: ShowRecommendation[];
  seatMapAvailable?: boolean;
}

interface ChatInterfaceProps {
  onSendMessage: (text: string) => Promise<ChatResponse>;
  isLoading: boolean;
  onSelectShow: (showId: string) => void;
  onRequestBooking: (showId: string, seats: string[]) => void;
}

export function ChatInterface({
  onSendMessage,
  isLoading,
  onSelectShow,
  onRequestBooking,
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "intro",
      sender: "assistant",
      text: "👋 Welcome to **CinePilot AI**! I'm your agentic movie concierge. Tell me what you'd like to watch or where you want to go. I'll search across BookMyShow & District, analyze live seat layouts, and find contiguous center seats for you.",
    },
  ]);
  const [input, setInput] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const quickPrompts = [
    "3 tickets in Bangalore this Saturday evening near Brookefield after 6 PM under ₹1000",
    "Best IMAX shows for Dune 2 today with centre seats",
    "Find evening shows for Interstellar in Koramangala",
    "Compare ticket prices across BookMyShow and District",
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const handleSend = async (textToSend?: string) => {
    const query = textToSend || input;
    if (!query.trim() || isLoading) return;

    const userMsg: Message = {
      id: `user-${Date.now()}`,
      sender: "user",
      text: query,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");

    try {
      const response = await onSendMessage(query);
      const assistantMsg: Message = {
        id: `asst-${Date.now()}`,
        sender: "assistant",
        text: response.reply,
        recommendations: response.recommendations,
        seatMapAvailable: !!response.seat_map,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: "assistant",
          text: `⚠️ I encountered an error while consulting providers: ${err.message || "Unknown error"}. Please try again.`,
        },
      ]);
    }
  };

  return (
    <div className="flex h-[calc(100vh-4.5rem)] flex-col bg-cinema-950">
      {/* Messages Stream */}
      <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
        <div className="mx-auto max-w-4xl space-y-6">
          {messages.map((m) => {
            const isUser = m.sender === "user";
            return (
              <div key={m.id} className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] sm:max-w-[78%] rounded-2xl p-4 sm:p-5 transition-all shadow-md ${
                    isUser
                      ? "bg-cinema-gold text-cinema-950 font-medium rounded-tr-none"
                      : "bg-cinema-900/90 border border-cinema-800 text-slate-100 rounded-tl-none"
                  }`}
                >
                  {/* Message body */}
                  <div className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap leading-relaxed">
                    {m.text}
                  </div>

                  {/* Recommendation Cards */}
                  {m.recommendations && m.recommendations.length > 0 && (
                    <div className="mt-5 space-y-3 pt-3 border-t border-cinema-800/80">
                      <p className="text-xs font-semibold uppercase tracking-wider text-cinema-gold">
                        AI Recommended Options
                      </p>
                      <div className="grid gap-3 sm:grid-cols-2">
                        {m.recommendations.map((rec) => (
                          <div
                            key={rec.rank}
                            className="rounded-xl border border-cinema-700/70 bg-cinema-850 p-3.5 hover:border-cinema-gold/60 transition group"
                          >
                            <div className="flex items-center justify-between">
                              <span className="rounded bg-cinema-gold/20 px-2 py-0.5 text-[11px] font-bold text-cinema-gold border border-cinema-gold/30">
                                {rec.strategy.replace("_", " ").toUpperCase()}
                              </span>
                              <span className="text-xs font-semibold text-emerald-400">
                                {Math.round(rec.match_score * 100)}% Match
                              </span>
                            </div>

                            <h4 className="mt-2 text-sm font-bold text-white group-hover:text-cinema-gold transition">
                              {rec.show.theatre_name}
                            </h4>

                            <div className="mt-1 flex items-center space-x-2 text-xs text-slate-300">
                              <span className="font-semibold text-white">{rec.show.start_time}</span>
                              <span>•</span>
                              <span>{rec.show.screen_format}</span>
                              <span>•</span>
                              <span className="capitalize">{rec.show.provider}</span>
                            </div>

                            {rec.best_seat_block && (
                              <div className="mt-2.5 rounded-lg bg-cinema-900/80 p-2 border border-cinema-800/80 text-xs">
                                <div className="flex items-center space-x-1.5 text-cinema-gold font-medium">
                                  <Armchair className="h-3.5 w-3.5" />
                                  <span>
                                    Row {rec.best_seat_block.row} ({rec.best_seat_block.seats.join(", ")})
                                  </span>
                                </div>
                                <p className="mt-1 text-[11px] text-slate-400 line-clamp-2">
                                  {rec.best_seat_block.reason}
                                </p>
                              </div>
                            )}

                            <div className="mt-3 flex items-center justify-between pt-2 border-t border-cinema-800 text-xs">
                              <div>
                                <span className="text-slate-400">Total: </span>
                                <span className="font-bold text-white">₹{rec.total_cost}</span>
                              </div>
                              <div className="flex space-x-2">
                                <button
                                  onClick={() => onSelectShow(rec.show.id)}
                                  className="flex items-center space-x-1 rounded-md bg-cinema-750 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-cinema-700 transition"
                                >
                                  <span>Seats</span>
                                  <ChevronRight className="h-3 w-3" />
                                </button>
                                {rec.best_seat_block && (
                                  <button
                                    onClick={() => onRequestBooking(rec.show.id, rec.best_seat_block!.seat_ids)}
                                    className="flex items-center space-x-1 rounded-md bg-cinema-gold px-2.5 py-1 text-xs font-bold text-cinema-950 hover:bg-amber-400 transition"
                                  >
                                    <Ticket className="h-3 w-3" />
                                    <span>Book</span>
                                  </button>
                                )}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {/* Live Agent Thinking Indicator */}
          {isLoading && (
            <div className="flex justify-start">
              <div className="flex items-center space-x-3 rounded-2xl rounded-tl-none border border-cinema-800 bg-cinema-900/90 px-4 py-3 text-sm text-slate-300">
                <Sparkles className="h-4 w-4 animate-spin text-cinema-gold" />
                <span className="animate-pulse">
                  Agent orchestrating: researching providers, evaluating seat maps & scoring viewing geometry...
                </span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Quick Suggestion Chips */}
      <div className="border-t border-cinema-800/80 bg-cinema-900/40 px-4 py-2.5 sm:px-6">
        <div className="mx-auto flex max-w-4xl space-x-2 overflow-x-auto pb-1 scrollbar-none">
          <span className="flex items-center text-xs font-medium text-slate-500 whitespace-nowrap mr-1">
            Try:
          </span>
          {quickPrompts.map((prompt, i) => (
            <button
              key={i}
              onClick={() => handleSend(prompt)}
              className="rounded-full border border-cinema-800 bg-cinema-900 px-3 py-1 text-xs text-slate-300 hover:border-cinema-gold hover:text-white transition whitespace-nowrap flex-shrink-0"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>

      {/* Input Bar */}
      <div className="border-t border-cinema-800/80 bg-cinema-950 p-4 sm:px-6">
        <div className="mx-auto flex max-w-4xl items-center space-x-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Type your request... e.g., '3 tickets near Brookefield this Saturday after 6 PM under ₹1000'"
            className="flex-1 rounded-xl border border-cinema-800 bg-cinema-900 px-4 py-3 text-sm text-white placeholder-slate-500 focus:border-cinema-gold focus:outline-none transition shadow-inner"
          />
          <button
            onClick={() => handleSend()}
            disabled={isLoading || !input.trim()}
            className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 disabled:opacity-40 transition"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
