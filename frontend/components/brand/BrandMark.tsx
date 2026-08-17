import { cn } from "@/lib/utils";

interface BrandMarkProps {
  className?: string;
}

export function BrandMark({ className }: BrandMarkProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn("h-6 w-6", className)}
      aria-hidden="true"
    >
      {/* tige */}
      <path
        d="M16 30V8"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
      />
      {/* grains — étages successifs */}
      <path
        d="M16 14c-3.2-1.8-6.2-1.6-8.4 0 2.2 1.6 5.2 1.8 8.4 0Z"
        fill="currentColor"
      />
      <path
        d="M16 10.5c-3.2-1.8-6.2-1.6-8.4 0 2.2 1.6 5.2 1.8 8.4 0Z"
        fill="currentColor"
      />
      <path
        d="M16 7c-3.2-1.8-6.2-1.6-8.4 0 2.2 1.6 5.2 1.8 8.4 0Z"
        fill="currentColor"
      />
      <path
        d="M16 14c3.2-1.8 6.2-1.6 8.4 0-2.2 1.6-5.2 1.8-8.4 0Z"
        fill="currentColor"
      />
      <path
        d="M16 10.5c3.2-1.8 6.2-1.6 8.4 0-2.2 1.6-5.2 1.8-8.4 0Z"
        fill="currentColor"
      />
      <path
        d="M16 7c3.2-1.8 6.2-1.6 8.4 0-2.2 1.6-5.2 1.8-8.4 0Z"
        fill="currentColor"
      />
      {/* barbes supérieures */}
      <path d="M16 3.5 12.5 6M16 3.5 19.5 6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}
