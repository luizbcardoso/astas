const THICKEST = 70;
const AIR = 0.92;

function shares<T extends { works: number }>(parts: T[], least: number) {
  const total = parts.reduce((sum, part) => sum + part.works, 0);
  const room = parts.reduce((sum, part) => sum + Math.max(part.works / total, least), 0);
  return parts.map((part) => ({ ...part, share: part.works / total, height: (100 * Math.max(part.works / total, least)) / room }));
}

export const thickness = (parts: { works: number }[], least: number) =>
  Math.min(THICKEST, ...shares(parts, least).map(({ share, height }) => (AIR * height) / share));

export function ribbons<T extends { works: number }>(parts: T[], least: number, whole = thickness(parts, least)) {
  let [start, top] = [(100 - whole) / 2, 0];
  return shares(parts, least).map((part) => {
    const thick = whole * part.share;
    const end = top + (part.height - thick) / 2;
    const path = `M0,${start} C50,${start} 50,${end} 100,${end} V${end + thick} C50,${end + thick} 50,${start + thick} 0,${start + thick}Z`;
    start += thick;
    top += part.height;
    return { ...part, path, cap: `M100,${end} V${end + thick}` };
  });
}
