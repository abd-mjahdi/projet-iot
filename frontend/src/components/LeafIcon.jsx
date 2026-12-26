export function LeafMark({ className = '', size = 40 }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M32 58c1-18 16-28 26-32-4 16-14 24-26 28-12-4-22-12-26-28 10 4 25 14 26 32Z"
        fill="#2D6A4F"
      />
      <path
        d="M32 58c0-16 10-26 20-32-6 14-12 22-20 26-8-4-14-12-20-26 10 6 20 16 20 32Z"
        fill="#95D5B2"
        opacity="0.85"
      />
      <path
        d="M32 58V18"
        stroke="#D8F3DC"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <path
        d="M32 36c6-4 10-6 14-7M32 28c-5-3-9-5-13-6"
        stroke="#1B4332"
        strokeWidth="1.4"
        strokeLinecap="round"
        opacity="0.45"
      />
    </svg>
  );
}

export function PlantIllustration({ className = '' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 160 140"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <ellipse cx="80" cy="124" rx="36" ry="8" fill="#1B4332" opacity="0.12" />
      <path d="M58 118h44c3 0 5 2 5 5v4H53v-4c0-3 2-5 5-5Z" fill="#1B4332" />
      <path d="M62 108h36c2 0 4 2 4 4v6H58v-6c0-2 2-4 4-4Z" fill="#2D6A4F" />
      <path d="M80 108V48" stroke="#1B4332" strokeWidth="3" strokeLinecap="round" />
      <path
        d="M80 78c-18-2-32-16-34-34 18 4 30 16 34 34Z"
        fill="#2D6A4F"
      />
      <path
        d="M80 70c18-4 34-18 36-36-20 6-32 18-36 36Z"
        fill="#40916C"
      />
      <path
        d="M80 58c-12-10-18-24-16-38 16 8 18 24 16 38Z"
        fill="#95D5B2"
      />
      <path
        d="M80 62c10-8 22-14 34-14-10 14-22 16-34 14Z"
        fill="#74C69D"
      />
      <circle cx="80" cy="46" r="5" fill="#D8F3DC" />
    </svg>
  );
}

export function CameraOffIcon() {
  return (
    <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <rect x="6" y="14" width="28" height="20" rx="4" stroke="#52796F" strokeWidth="2" />
      <path d="M34 20l8-4v16l-8-4" stroke="#52796F" strokeWidth="2" strokeLinejoin="round" />
      <path d="M10 10l28 28" stroke="#9B2226" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}
