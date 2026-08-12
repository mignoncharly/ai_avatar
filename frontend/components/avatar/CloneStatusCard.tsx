"use client";

import { motion } from "framer-motion";
import { Loader2, CheckCircle2, AlertTriangle, ExternalLink } from "lucide-react";
import Link from "next/link";
import { useDictionary } from "@/lib/i18n-client";
import type { DatasetRead } from "@/types/api";

type CloneStatusCardProps = {
  status: string;
  error: string | null;
  dataset: DatasetRead | null;
};

export function CloneStatusCard({ status, error, dataset }: CloneStatusCardProps) {
  const copy = useDictionary();
  const getStatusDisplay = () => {
    switch (status) {
      case "uploading":
        return { icon: Loader2, label: copy.avatar.statusUploading, color: "text-slate-950", animate: true };
      case "analyzing dataset":
        return { icon: Loader2, label: copy.avatar.statusAnalyzing, color: "text-teal-600", animate: true };
      case "ready":
        return { icon: CheckCircle2, label: copy.avatar.statusReady, color: "text-teal-600", animate: false };
      case "failed":
        return { icon: AlertTriangle, label: copy.avatar.statusFailed, color: "text-red-600", animate: false };
      default:
        return { icon: Loader2, label: copy.avatar.statusIdle, color: "text-slate-400", animate: false };
    }
  };

  const display = getStatusDisplay();
  const Icon = display.icon;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-lg shadow-slate-100"
    >
      <div className="flex flex-col items-center text-center">
        <div className={`mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-50 ${display.color}`}>
          <Icon size={32} className={display.animate ? "animate-spin" : ""} />
        </div>
        <h3 className="text-xl font-black text-slate-950">{display.label}</h3>
        <p className="mt-2 text-sm font-medium text-slate-500 max-w-xs">
          {status === "ready" 
            ? copy.avatar.readyText
            : status === "analyzing dataset"
            ? copy.avatar.analyzingText
            : copy.avatar.reviewingText}
        </p>

        {error && (
          <div className="mt-6 rounded-2xl bg-red-50 p-4 border border-red-100">
            <p className="text-xs font-black uppercase tracking-widest text-red-400 mb-1">{copy.avatar.issue}</p>
            <p className="text-sm font-bold text-red-700">{error}</p>
          </div>
        )}

        {dataset && (
          <div className="mt-8 w-full space-y-4 pt-6 border-t border-slate-100">
            <div className="flex justify-between text-xs font-bold">
              <span className="text-slate-400 uppercase tracking-widest">{copy.avatar.datasetId}</span>
              <span className="font-mono text-slate-900">{dataset.id.slice(0, 8)}...</span>
            </div>
            <div className="flex justify-between text-xs font-bold">
              <span className="text-slate-400 uppercase tracking-widest">{copy.avatar.validation}</span>
              <span className={`capitalize ${dataset.validation_status === "valid" ? "text-teal-600" : "text-amber-600"}`}>
                {dataset.validation_status}
              </span>
            </div>
            
            <Link 
              href="/dashboard/clones" 
              className="flex items-center justify-center gap-2 w-full mt-4 rounded-xl bg-slate-100 py-3 text-sm font-bold text-slate-900 hover:bg-slate-200 transition-colors"
            >
              {copy.avatar.viewClones} <ExternalLink size={14} />
            </Link>
          </div>
        )}
      </div>
    </motion.div>
  );
}
