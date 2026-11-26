"use client";

import React from "react";
import { Film, MapPin, Activity, Bell, Sparkles } from "lucide-react";

interface NavbarProps {
  currentCity: string;
  onCityChange: (city: string) => void;
  activeTab: string;
  onTabChange: (tab: string) => void;
  onOpenTraces: () => void;
  onOpenWatchlist: () => void;
}

export function Navbar({
  currentCity,
  onCityChange,
  activeTab,
  onTabChange,
  onOpenTraces,
  onOpenWatchlist,
}: NavbarProps) {
  const cities = ["Bangalore", "Mumbai", "Delhi-NCR", "Hyderabad"];

  return (
    <header className="sticky top-0 z-50 border-b border-cinema-700/60 bg-cinema-950/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        {/* Brand */}
        <div className="flex items-center space-x-3 cursor-pointer" onClick={() => onTabChange("chat")}>
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold shadow-goldGlow">
            <Film className="h-5 w-5 text-cinema-950" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xl font-bold tracking-tight text-white">CinePilot</span>
              <span className="rounded bg-cinema-gold/15 px-1.5 py-0.5 text-xs font-semibold text-cinema-gold border border-cinema-gold/30">
                AI
              </span>
            </div>
            <p className="text-xs text-slate-400">Agentic Movie & Ticket Concierge</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="hidden md:flex items-center space-x-1 rounded-xl bg-cinema-900/90 p-1 border border-cinema-800">
          {[
            { id: "chat", label: "AI Concierge", icon: Sparkles },
            { id: "movies", label: "Movies" },
            { id: "shows", label: "Showtimes & Compare" },
            { id: "seats", label: "Seat Intelligence" },
          ].map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id)}
                className={`flex items-center space-x-1.5 rounded-lg px-3.5 py-1.5 text-sm font-medium transition-all ${
                  isActive
                    ? "bg-cinema-800 text-white shadow-sm border border-cinema-700 text-cinema-gold"
                    : "text-slate-400 hover:text-slate-200 hover:bg-cinema-850"
                }`}
              >
                {Icon && <Icon className={`h-4 w-4 ${isActive ? "text-cinema-gold" : "text-slate-400"}`} />}
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Right Controls */}
        <div className="flex items-center space-x-3">
          {/* City selector */}
          <div className="relative flex items-center rounded-lg bg-cinema-900 px-2.5 py-1.5 border border-cinema-800 text-sm text-slate-300">
            <MapPin className="mr-1.5 h-4 w-4 text-cinema-gold" />
            <select
              value={currentCity}
              onChange={(e) => onCityChange(e.target.value)}
              className="bg-transparent font-medium text-white focus:outline-none cursor-pointer"
            >
              {cities.map((c) => (
                <option key={c} value={c} className="bg-cinema-900 text-white">
                  {c}
                </option>
              ))}
            </select>
          </div>

          {/* Watchlist button */}
          <button
            onClick={onOpenWatchlist}
            title="Availability Watchlist"
            className="rounded-lg border border-cinema-800 bg-cinema-900 p-2 text-slate-400 hover:text-cinema-gold hover:border-cinema-700 transition"
          >
            <Bell className="h-4 w-4" />
          </button>

          {/* Observability traces toggle */}
          <button
            onClick={onOpenTraces}
            className="flex items-center space-x-1.5 rounded-lg border border-cinema-800 bg-cinema-900 px-3 py-1.5 text-xs font-medium text-slate-300 hover:text-white hover:border-cinema-700 transition"
          >
            <Activity className="h-3.5 w-3.5 text-emerald-400" />
            <span className="hidden sm:inline">Agent Traces</span>
          </button>
        </div>
      </div>
    </header>
  );
}
