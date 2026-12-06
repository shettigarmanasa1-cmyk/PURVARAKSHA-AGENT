export default function Logo({ size = 42 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none"
      aria-hidden="true">
      <rect width="64" height="64" rx="17" fill="#0c3026"/>
      <path d="M32 9L51 18V33C51 44 42 52 32 57C22 52 13 44 13 33V18L32 9Z"
        fill="#34d399" fillOpacity=".12"
        stroke="#34d399" strokeWidth="2"/>
      <path d="M32 20V32M20 32H44M32 32V44"
        stroke="#6ee7b7" strokeWidth="2"/>
      <circle cx="32" cy="20" r="4" fill="#6ee7b7"/>
      <circle cx="20" cy="32" r="4" fill="#6ee7b7"/>
      <circle cx="44" cy="32" r="4" fill="#6ee7b7"/>
      <circle cx="32" cy="44" r="4" fill="#6ee7b7"/>
      <circle cx="32" cy="32" r="5" fill="#34d399"/>
    </svg>
  );
}

