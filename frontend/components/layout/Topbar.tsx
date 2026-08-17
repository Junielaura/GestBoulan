"use client";

import React from "react";
import { Bell, Menu, Search } from "lucide-react";

interface TopbarProps {
  onMenuClick?: () => void;
  userName?: string;
}

export const Topbar: React.FC<TopbarProps> = ({ onMenuClick, userName }) => {
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-4 border-b border-border bg-background/80 px-4 backdrop-blur-md sm:px-6">
      {onMenuClick && (
        <button
          type="button"
          onClick={onMenuClick}
          className="inline-flex items-center justify-center rounded-md p-2 text-muted-foreground hover:bg-muted lg:hidden"
          aria-label="Ouvrir le menu"
        >
          <Menu className="h-5 w-5" />
        </button>
      )}

      <div className="relative hidden max-w-md flex-1 md:block">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <input
          type="search"
          placeholder="Rechercher..."
          className="w-full rounded-md border border-input bg-card py-2 pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
        />
      </div>

      <div className="ml-auto flex items-center gap-3">
        <button
          type="button"
          className="relative inline-flex items-center justify-center rounded-md p-2 text-muted-foreground hover:bg-muted"
          aria-label="Notifications"
        >
          <Bell className="h-5 w-5" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-harvest" />
        </button>
        {userName && (
          <div className="hidden h-8 w-8 items-center justify-center rounded-full bg-brand text-sm font-semibold text-white sm:flex">
            {(userName || "U").charAt(0).toUpperCase()}
          </div>
        )}
      </div>
    </header>
  );
};