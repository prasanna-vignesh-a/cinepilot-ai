"use client";

import React, { useState } from "react";
import { Movie } from "../lib/types";
import { Star, Clock, Calendar, Search, Film } from "lucide-react";

interface MovieDiscoveryProps {
  movies: Movie[];
  onSelectMovie: (movieTitle: string) => void;
}

export function MovieDiscovery({ movies, onSelectMovie }: MovieDiscoveryProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedGenre, setSelectedGenre] = useState("ALL");

  const allGenres = Array.from(new Set(movies.flatMap((m) => m.genre)));

  const filteredMovies = movies.filter((m) => {
    const matchesSearch =
      m.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      m.synopsis.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesGenre = selectedGenre === "ALL" || m.genre.includes(selectedGenre);
    return matchesSearch && matchesGenre;
  });

  return (
    <div className="flex flex-col h-full overflow-y-auto px-4 py-6 bg-cinema-950">
      <div className="mx-auto w-full max-w-6xl space-y-6">
        {/* Header & Search */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-cinema-800 pb-4">
          <div>
            <h2 className="text-xl font-bold text-white">Currently Playing in Cinemas</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Verified showtimes, languages, and screen formats
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                type="text"
                placeholder="Search movies..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-48 sm:w-64 rounded-lg border border-cinema-800 bg-cinema-900 py-2 pl-9 pr-3 text-xs text-white placeholder-slate-500 focus:border-cinema-gold focus:outline-none"
              />
            </div>

            <select
              value={selectedGenre}
              onChange={(e) => setSelectedGenre(e.target.value)}
              className="rounded-lg border border-cinema-800 bg-cinema-900 px-3 py-2 text-xs text-slate-200 focus:outline-none"
            >
              <option value="ALL">All Genres</option>
              {allGenres.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Movies Grid */}
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {filteredMovies.map((movie) => (
            <div
              key={movie.id}
              className="flex flex-col overflow-hidden rounded-2xl border border-cinema-800 bg-cinema-900/80 shadow-lg hover:border-cinema-gold/60 transition group"
            >
              {/* Poster thumbnail */}
              <div className="relative h-64 w-full overflow-hidden bg-cinema-850">
                <img
                  src={movie.poster_url}
                  alt={movie.title}
                  className="h-full w-full object-cover group-hover:scale-105 transition duration-500"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-cinema-950 via-transparent to-transparent" />
                <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between">
                  <span className="rounded bg-black/70 px-2 py-0.5 text-xs font-bold text-white backdrop-blur-sm border border-white/20">
                    {movie.certification} • {movie.language}
                  </span>
                  <div className="flex items-center space-x-1 rounded bg-black/70 px-2 py-0.5 text-xs font-bold text-amber-400 backdrop-blur-sm border border-amber-400/30">
                    <Star className="h-3.5 w-3.5 fill-amber-400" />
                    <span>{movie.rating}</span>
                  </div>
                </div>
              </div>

              {/* Content */}
              <div className="flex flex-1 flex-col p-5">
                <h3 className="text-lg font-bold text-white group-hover:text-cinema-gold transition">
                  {movie.title}
                </h3>
                <div className="mt-1 flex items-center space-x-2 text-xs text-slate-400">
                  <div className="flex items-center space-x-1">
                    <Clock className="h-3 w-3" />
                    <span>{movie.duration_minutes} min</span>
                  </div>
                  <span>•</span>
                  <span>{movie.genre.join(", ")}</span>
                </div>

                <p className="mt-3 text-xs text-slate-300 line-clamp-3 leading-relaxed flex-1">
                  {movie.synopsis}
                </p>

                {/* Formats Pills */}
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {movie.available_formats.map((fmt) => (
                    <span
                      key={fmt}
                      className="rounded bg-cinema-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300 border border-cinema-700"
                    >
                      {fmt}
                    </span>
                  ))}
                </div>

                {/* Action button */}
                <button
                  onClick={() => onSelectMovie(movie.title)}
                  className="mt-5 w-full rounded-xl bg-gradient-to-tr from-cinema-amber to-cinema-gold py-2.5 text-xs font-bold text-cinema-950 shadow-goldGlow hover:opacity-95 transition"
                >
                  Find Available Shows
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
