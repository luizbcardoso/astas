export interface Circle { x: number; y: number; radius: number }

const FULL = 2 * Math.PI;
const turn = (from: number, to: number) => (((to - from) % FULL) + FULL) % FULL;
const along = ({ x, y }: Circle, radius: number, angle: number) => ({ x: x + radius * Math.cos(angle), y: y + radius * Math.sin(angle) });
const towards = (from: { x: number; y: number }, to: { x: number; y: number }) => Math.atan2(to.y - from.y, to.x - from.x);
const arc = (radius: number, angle: number, sweep: 0 | 1, { x, y }: { x: number; y: number }) => `A${radius} ${radius} 0 ${angle > Math.PI ? 1 : 0} ${sweep} ${x.toFixed(2)} ${y.toFixed(2)}`;

export function contour(circles: Circle[], margin: number, bend: number) {
  const meetings = circles.map((circle, index) => circles.flatMap((other, next) => {
    const distance = Math.hypot(other.x - circle.x, other.y - circle.y);
    const [own, reach] = [circle.radius + margin + bend, other.radius + margin + bend];
    if (index === next || distance >= own + reach) return [];
    const half = Math.acos((own ** 2 + distance ** 2 - reach ** 2) / (2 * own * distance));
    const middle = towards(circle, other);
    return [{ next, enter: middle - half, leave: middle + half }];
  }));
  const exposed = (index: number, angle: number, next: number) => {
    const point = along(circles[index], circles[index].radius + margin + bend, angle);
    return circles.every((other, at) => at === index || at === next || Math.hypot(point.x - other.x, point.y - other.y) >= other.radius + margin + bend);
  };
  const starts = new Map(meetings.flatMap((all, index) => all.filter(({ leave, next }) => exposed(index, leave, next)).map(({ leave, next }) => [`${index} ${next}`, { index, angle: leave }])));

  const paths = circles.filter((_, index) => !meetings[index].length).map((circle) => {
    const radius = circle.radius + margin;
    const [right, left] = [along(circle, radius, 0), along(circle, radius, Math.PI)];
    return `M${right.x} ${right.y}${arc(radius, 0, 1, left)}${arc(radius, 0, 1, right)}Z`;
  });
  for (const [key, first] of starts) {
    let step: typeof first | undefined = first;
    let turned = 0;
    const from = along(circles[first.index], circles[first.index].radius + margin, first.angle);
    let path = `M${from.x.toFixed(2)} ${from.y.toFixed(2)}`;
    starts.delete(key);
    while (step) {
      const { index, angle }: typeof first = step;
      const [circle, radius] = [circles[index], circles[index].radius + margin];
      const { next, enter } = meetings[index].reduce((a, b) => (turn(angle, b.enter) < turn(angle, a.enter) ? b : a));
      const center = along(circle, radius + bend, enter);
      const inward = turn(towards(center, circles[next]), towards(center, circle));
      path += arc(radius, turn(angle, enter), 1, along(circle, radius, enter));
      path += arc(bend, inward, 0, along(circles[next], circles[next].radius + margin, towards(circles[next], center)));
      turned += turn(angle, enter) - inward;
      step = starts.get(`${next} ${index}`);
      starts.delete(`${next} ${index}`);
    }
    if (turned > 0) paths.push(`${path}Z`);
  }
  return paths.join("");
}
