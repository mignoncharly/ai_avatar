"use client";

import { Upload, CheckCircle2 } from "lucide-react";
import { useDictionary } from "@/lib/i18n-client";

type FileInputProps = {
  label: string;
  accept: string;
  file: File | null;
  onChange: (file: File | null) => void;
  help?: string;
  id: string;
};

export function FileInput({
  label,
  accept,
  file,
  onChange,
  help,
  id
}: FileInputProps) {
  const copy = useDictionary();
  return (
    <div className="group relative flex flex-col gap-4 rounded-3xl border border-slate-200 bg-white p-6 transition-all hover:border-teal-200 hover:shadow-md">
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <label htmlFor={id} className="text-sm font-black text-slate-950 cursor-pointer">
            {label}
          </label>
          {help && <p className="text-xs font-semibold text-slate-500">{help}</p>}
        </div>
        {file ? (
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-teal-50 text-teal-600">
            <CheckCircle2 size={20} />
          </div>
        ) : (
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-50 text-slate-400 group-hover:bg-teal-50 group-hover:text-teal-600 transition-colors">
            <Upload size={20} />
          </div>
        )}
      </div>

      <div className="relative">
        <input
          id={id}
          type="file"
          accept={accept}
          onChange={(e) => onChange(e.target.files?.[0] ?? null)}
          className="absolute inset-0 z-10 h-full w-full cursor-pointer opacity-0"
        />
        <div className={`flex w-full items-center gap-3 rounded-2xl border border-slate-100 px-4 py-3 text-sm font-bold transition-colors ${
          file ? "bg-teal-50 text-teal-700 border-teal-100" : "bg-slate-50 text-slate-400"
        }`}>
          <span className="truncate">
            {file ? file.name : copy.avatar.selectFile}
          </span>
        </div>
      </div>
    </div>
  );
}
