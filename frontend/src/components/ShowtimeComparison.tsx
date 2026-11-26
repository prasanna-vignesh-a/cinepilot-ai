"use client";

import React, { useState } from "react";
import { Showtime } from "../lib/types";
import { Clock, MapPin, Star, Filter, Armchair, ExternalLink } from "lucide-react";

interface ShowtimeComparisonProps {
  showtimes: Showtime[];
  onSelectShow: (showId: string) => void;
  onRequestBooking: (showId: string) => void;
}

export function ShowtimeComparison({
  showtimes,
  onSelectShow,
  onRequestBooking,
}: ShowtimeComparisonProps) {
  const [selectedFormat, setSelectedFormat] = useState<string>("ALL");
  const [selectedPlatform, setSelectedPlatform] = useState<string>("ALL");
  const [selectedTimeFilter, setSelectedTimeFilter] = useState<string>("ALL");

  // Filtering
  const filteredShows = showtimes.filter((s) => {
    if (selectedFormat !== "ALL" && !s.screen_format.toLowerCase().includes(selectedFormat.toLowerCase())) {
      return false;
    }
    if (selectedPlatform !== "ALL" && s.provider.toLowerCase() !== selectedPlatform.toLowerCase()) {
      return false;
    }
    if (selectedTimeFilter === "EVENING" && s.start_time < "17:00") {
      return false;
    }
    if (selectedTimeFilter === "NIGHT" && s.start_time < "20:00") {
      return false;
    }
    if (selectedTimeFilter === "AFTERNOON" && (s.start_time < "12:00" || s.start_time >= "17:00")) {
      return false;
    }
    return true;
  });

  return (
    <div className="flex flex-col h-full overflow-y-auto px-4 py-6 bg-cinema-950">
      <div className="mx-auto w-full max-w-6xl space-y-6">
        {/* Header & Filter Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-cinema-800 pb-4">
          <div>
            <h2 className="text-xl font-bold text-white">Cross-Platform Showtime Comparison</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Comparing live schedules and verified ticket prices across BookMyShow & District
            </p>
          </div>

          {/* Quick Filters */}
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {/* Format Filter */}
            <select
              value={selectedFormat}
              onChange={(e) => setSelectedFormat(e.target.value)}
              className="rounded-lg border border-cinema-800 bg-cinema-900 px-3 py-1.5 text-slate-200 focus:outline-none"
            >
              <option value="ALL">All Formats</option>
              <option value="IMAX">IMAX</option>
              <option value="4DX">4DX</option>
              <option value="Dolby Atmos">Dolby Atmos</option>
              <option value="2D">Standard 2D</option>
            </select>

            {/* Platform Filter */}
            <select
              value={selectedPlatform}
              onChange={(e) => setSelectedPlatform(e.target.value)}
              className="rounded-lg border border-cinema-800 bg-cinema-900 px-3 py-1.5 text-slate-200 focus:outline-none"
            >
              <option value="ALL">All Platforms</option>
              <option value="bookmyshow">BookMyShow</option>
              <option value="district">District</option>
            </select>

            {/* Time Filter */}
            <select
              value={selectedTimeFilter}
              onChange={(e) => setSelectedTimeFilter(e.target.value)}
              className="rounded-lg border border-cinema-800 bg-cinema-900 px-3 py-1.5 text-slate-200 focus:outline-none"
            >
              <option value="ALL">All Showtimes</option>
              <option value="AFTERNOON">Afternoon (12-5 PM)</option>
              <option value="EVENING">Evening (After 5 PM)</option>
              <option value="NIGHT">Night (After 8 PM)</option>
            </select>
          </div>
        </div>

        {/* Shows Grid */}
        <div className="grid gap-4 md:grid-cols-2">
          {filteredShows.map((show) => {
            const isBMS = show.provider === "bookmyshow";
            return (
              <div
                key={show.id}
                className="rounded-2xl border border-cinema-800 bg-cinema-900/80 p-5 hover:border-cinema-gold/60 transition shadow-lg group"
              >
                {/* Top Row: Provider & Format Badges */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <span
                      className={`rounded px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider ${
                        isBMS
                          ? "bg-red-500/15 text-red-400 border border-red-500/30"
                          : "bg-indigo-500/15 text-indigo-400 border border-indigo-500/30"
                      }`}
                    >
                      {show.provider}
                    </span>
                    <span className="rounded bg-cinema-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300 border border-cinema-700">
                      {show.screen_format}
                    </span>
                  </div>
                  <div className="flex items-center space-x-1 text-xs text-amber-400 font-semibold">
                    <Star className="h-3.5 w-3.5 fill-amber-400" />
                    <span>{show.theatre_rating}</span>
                  </div>
                </div>

                {/* Movie Title & Theatre */}
                <h3 className="mt-3 text-base font-bold text-white group-hover:text-cinema-gold transition">
                  {show.movie_title}
                </h3>
                <div className="mt-1 flex items-center space-x-1.5 text-xs text-slate-400">
                  <MapPin className="h-3.5 w-3.5 text-slate-500 flex-shrink-0" />
                  <span className="truncate">{show.theatre_name}</span>
                  <span>•</span>
                  <span>{show.theatre_distance_km} km</span>
                </div>

                {/* Timing & Screen */}
                <div className="mt-4 flex items-center justify-between rounded-xl bg-cinema-850 p-3 border border-cinema-800">
                  <div className="flex items-center space-x-2">
                    <Clock className="h-4 w-4 text-cinema-gold" />
                    <div>
                      <div className="text-sm font-bold text-white">{show.start_time}</div>
                      <div className="text-[11px] text-slate-400">{show.show_date} • {show.screen_name}</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-bold text-white">
                      ₹{show.min_price} - ₹{show.max_price}
                    </div>
                    <div className="text-[11px] text-emerald-400 font-medium">Available</div>
                  </div>
                </div>

                {/* Actions */}
                <div className="mt-4 flex items-center justify-end space-x-2 pt-2 border-t border-cinema-800/80">
                  <button
                    onClick={() => onSelectShow(show.id)}
                    className="flex items-center space-x-1.5 rounded-lg border border-cinema-700 bg-cinema-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-cinema-700 transition"
                  >
                    <Armchair className="h-3.5 w-3.5 text-cinema-gold" />
                    <span>Inspect Seat Map</span>
                  </button>
                  <button
                    onClick={() => onRequestBooking(show.id)}
                    className="flex items-center space-x-1.5 rounded-lg bg-gradient-to-tr from-cinema-amber to-cinema-gold px-4 py-2 text-xs font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 transition"
                  >
                    <span>Book Show</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {filteredShows.length === 0 && (
          <div className="rounded-2xl border border-cinema-800 bg-cinema-900/40 p-12 text-center">
            <p className="text-slate-400 text-sm">No shows match your chosen filters.</p>
          </div>
        )}
      </div>
    </div>
  );
}
