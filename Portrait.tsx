// The ordering matches the four fixture engineers on the release team.
const people = [
  {
    name: "Mira Shah",
    skin: "#c7805d",
    hair: "#2a2236",
    shirt: "#9a416b",
    bg: "#ffdfc4",
    style: 0,
  },
  {
    name: "Theo Lim",
    skin: "#ffc090",
    hair: "#402e38",
    shirt: "#5353be",
    bg: "#dedaff",
    style: 1,
  },
  {
    name: "Hana Park",
    skin: "#edac80",
    hair: "#26223e",
    shirt: "#177968",
    bg: "#b1e5d9",
    style: 2,
  },
  {
    name: "Sam Ortiz",
    skin: "#b8704d",
    hair: "#3c2928",
    shirt: "#3661c1",
    bg: "#cce5fc",
    style: 3,
  },
];
export function Portrait({ name }: { name: string }) {
  const person = people.find((p) => p.name === name);
  if (!person) return null;
  const { skin, hair, shirt, bg, style } = person;
  return (
    <svg className="portrait" viewBox="0 0 48 48" aria-hidden>
      <rect width="48" height="48" fill={bg} />
      {style === 0 && (
        <g fill={hair}>
          <circle cx="27" cy="12" r="10" />
          <path d="M7 39Q6 6 24 7Q43 8 39 39Z" />
        </g>
      )}
      {style === 2 && <path fill={hair} d="M8 34Q5 4 24 5T40 34Q30 38 8 34" />}
      <path d="M3 49Q5 35 24 35T45 49" fill={shirt} />
      <path fill={skin} d="M19 27V37Q24 45 29 37V27" />
      <ellipse fill={skin} cx="24" cy="22" rx="12" ry="14" />
      <path
        fill={hair}
        d={
          [
            "M11 26Q6 8 24 7Q41 7 37 25Q29 20 26 13Q18 21 11 21",
            "M11 23Q4 6 20 7L15 4Q34 2 36 11Q41 16 36 23L32 14Q19 19 13 16Z",
            "M11 26Q7 7 23 7Q41 7 36 27L32 18H24L21 13V18H14Z",
            "M11 23Q4 18 10 11Q9 6 14 6Q16 1 21 5Q28 0 31 6Q39 4 38 12Q42 18 36 23L33 14Q19 18 14 14Z",
          ][style]
        }
      />
      <g fill="#251e30">
        <ellipse cx="18.5" cy="23" rx="1.3" ry="1.8" />
        <ellipse cx="29.5" cy="23" rx="1.3" ry="1.8" />
      </g>
      {(style === 1 || style === 3) && (
        <g fill="none" stroke={hair} strokeWidth="1.4">
          <circle cx="18" cy="23" r="4.2" />
          <circle cx="30" cy="23" r="4.2" />
          <path d="M22 23h4" />
        </g>
      )}
      <path
        d="M21 29q3 3 6 0"
        stroke="#6a3335"
        fill="none"
        strokeLinecap="round"
        strokeWidth="1.6"
      />
    </svg>
  );
}
