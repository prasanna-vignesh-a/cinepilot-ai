"use client";

import React, { useState, useEffect } from "react";
import { AvailabilityWatch } from "../lib/types";
import { fetchWatches, createWatch } from "../lib/api";
import { Bell, X, Plus, CheckCircle, Trash2, Eye } from "lucide-react";

interface WatchlistModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentCity: string;
}

export function WatchlistModal({ isOpen, onClose, currentCity }: WatchlistModalProps) {
  const [watches, setWatches] = useState<AvailabilityWatch[]>([]);
  const [movieTitle, setMovieTitle] = useState("");
  const [date, setDate] = useState("2024-11-30");
  const [partySize, setPartySize] = useState(2);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (isOpen) {
      loadWatches();
    }
  }, [isOpen]);

  const loadWatches = async () => {
    const list = await fetchWatches();
    setWatches(list);
  };

  const handleCreate = async () => {
    if (!movieTitle.trim()) return;
    setIsSubmitting(true);
    try {
      await createWatch({
        movie_title: movieTitle,
        city: currentCity,
        date: date,
        required_seats: partySize,
        seat_preference: "centre",
      });
      setMovieTitle("");
      await loadWatches();
    } catch (e) {
      console.error(e);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-lg rounded-3xl border border-cinema-700 bg-cinema-900 p-6 shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-full p-1.5 text-slate-400 hover:bg-cinema-800 hover:text-white transition"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="flex items-center space-x-2 text-cinema-gold">
          <Bell className="h-6 w-6" />
          <h2 className="text-lg font-bold text-white">Availability Watchlist</h2>
        </div>
        <p className="mt-1 text-xs text-slate-400">
          Get notified automatically when sold-out shows or prime center seats become available.
        </p>

        {/* Create Watch Form */}
        <div className="mt-5 rounded-2xl border border-cinema-800 bg-cinema-850 p-4 space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-cinema-gold">
            Create New Seat Watch
          </h3>
          <div className="space-y-2">
            <input
              type="text"
              placeholder="Movie title, e.g. Dune: Part Two"
              value={movieTitle}
              onChange={(e) => setMovieTitle(e.target.value)}
              className="w-full rounded-xl border border-cinema-800 bg-cinema-900 px-3.5 py-2 text-xs text-white placeholder-slate-500 focus:border-cinema-gold focus:outline-none"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="w-full rounded-xl border border-cinema-800 bg-cinema-900 px-3 py-2 text-xs text-white focus:outline-none"
              />
              <select
                value={partySize}
                onChange={(e) => setPartySize(Number(e.target.value))}
                className="w-full rounded-xl border border-cinema-800 bg-cinema-900 px-3 py-2 text-xs text-white focus:outline-none"
              >
                <option value={1}>1 Seat</option>
                <option value={2}>2 Contiguous Seats</option>
                <option value={3}>3 Contiguous Seats</option>
                <option value={4}>4 Contiguous Seats</option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              disabled={isSubmitting || !movieTitle.trim()}
              className="w-full flex items-center justify-center space-x-1.5 rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold py-2.5 text-xs font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 disabled:opacity-40 transition"
            >
              <Plus className="h-4 w-4" />
              <span>Start Monitoring Seats</span>
            </button>
          </div>
        </div>

        {/* Active Watches List */}
        <div className="mt-5 space-y-2.5">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Active Watchers ({watches.length})
          </h3>
          <div className="max-h-48 overflow-y-auto space-y-2 pr-1">
            {watches.length === 0 ? (
              <p className="text-xs text-slate-500 text-center py-4">No active watchers right now.</p>
            ) : (
              watches.map((w) => (
                <div
                  key={w.id}
                  className="flex items-center justify-between rounded-xl border border-cinema-800 bg-cinema-950 p-3 text-xs"
                >
                  <div>
                    <h4 className="font-bold text-white">{w.movie_title}</h4>
                    <p className="text-[11px] text-slate-400">
                      {w.city} • {w.date} • {w.required_seats} seats ({w.seat_preference})
                    </p>
                  </div>
                  <span className="flex items-center space-x-1 text-emerald-400 text-[11px] font-semibold">
                    <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                    <span>Polling</span>
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
