/** Orthogonal paths avoid the actual node shapes and their text rectangles. */
import type { Box, Point } from '../svg.js';

const EPSILON = 0.001;
const same = (a: Point, b: Point): boolean => Math.abs(a.x - b.x) < EPSILON && Math.abs(a.y - b.y) < EPSILON;
const distance = (a: Point, b: Point): number => Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
const inside = (p: Point, box: Box): boolean => p.x > box.x + EPSILON && p.x < box.x + box.width - EPSILON && p.y > box.y + EPSILON && p.y < box.y + box.height - EPSILON;
const within = (p: Point, box: Box): boolean => p.x >= box.x && p.x <= box.x + box.width && p.y >= box.y && p.y <= box.y + box.height;
export interface RoutedSegment { start: Point; end: Point }

function exits(box: Box, port: Point, next: Point): boolean {
  if (port.x === box.x) return next.x < port.x && next.y === port.y;
  if (port.x === box.x + box.width) return next.x > port.x && next.y === port.y;
  if (port.y === box.y) return next.y < port.y && next.x === port.x;
  return next.y > port.y && next.x === port.x;
}

function overlap(a: Point, b: Point, segments: RoutedSegment[]): number {
  let penalty = 0;
  for (const { start, end } of segments) {
    if (a.x === b.x && start.x === end.x && a.x === start.x) penalty += Math.max(0, Math.min(Math.max(a.y, b.y), Math.max(start.y, end.y)) - Math.max(Math.min(a.y, b.y), Math.min(start.y, end.y)));
    if (a.y === b.y && start.y === end.y && a.y === start.y) penalty += Math.max(0, Math.min(Math.max(a.x, b.x), Math.max(start.x, end.x)) - Math.max(Math.min(a.x, b.x), Math.min(start.x, end.x)));
  }
  return penalty * 12;
}

export function crossesBox(a: Point, b: Point, box: Box): boolean {
  if (Math.abs(a.x - b.x) < EPSILON) return a.x > box.x + EPSILON && a.x < box.x + box.width - EPSILON && Math.max(a.y, b.y) > box.y + EPSILON && Math.min(a.y, b.y) < box.y + box.height - EPSILON;
  if (Math.abs(a.y - b.y) < EPSILON) return a.y > box.y + EPSILON && a.y < box.y + box.height - EPSILON && Math.max(a.x, b.x) > box.x + EPSILON && Math.min(a.x, b.x) < box.x + box.width - EPSILON;
  throw new Error('BPMN routing requires orthogonal segments');
}

function simplify(points: Point[]): Point[] {
  const result: Point[] = [];
  for (const point of points) {
    const last = result[result.length - 1];
    if (last && same(last, point)) continue;
    const previous = result[result.length - 2];
    if (previous && last && ((previous.x === last.x && last.x === point.x) || (previous.y === last.y && last.y === point.y))) result.pop();
    result.push(point);
  }
  return result;
}

function ports(box: Box): Point[] {
  return [
    { x: box.x + box.width, y: box.y + box.height / 2 },
    { x: box.x, y: box.y + box.height / 2 },
    { x: box.x + box.width / 2, y: box.y },
    { x: box.x + box.width / 2, y: box.y + box.height },
  ];
}

/** Try short elbow paths first; a bounded visibility grid handles obstructed paths. */
export function routeFlow(from: Box, to: Box, obstacles: Box[], bounds: Box, avoid: RoutedSegment[] = []): Point[] {
  const clear = (a: Point, b: Point): boolean => !obstacles.some(box => crossesBox(a, b, box));
  const candidates = (box: Box) => ports(box).filter(point => within(point, bounds) && !obstacles.some(obstacle => inside(point, obstacle)));
  const starts = candidates(from); const ends = candidates(to);
  if (!starts.length || !ends.length) throw new Error('BPMN flow endpoint has no unobstructed port');
  const xs = new Set<number>([bounds.x + 8, bounds.x + bounds.width - 8]);
  const ys = new Set<number>([bounds.y + 8, bounds.y + bounds.height - 8]);
  for (const box of obstacles) {
    xs.add(box.x - 14); xs.add(box.x + box.width + 14);
    ys.add(box.y - 14); ys.add(box.y + box.height + 14);
  }
  for (const { start, end } of avoid) {
    if (start.x === end.x) { xs.add(start.x - 14); xs.add(start.x + 14); }
    if (start.y === end.y) { ys.add(start.y - 14); ys.add(start.y + 14); }
  }
  let best: Point[] | undefined; let bestCost = Infinity;
  const consider = (raw: Point[]) => {
    const path = simplify(raw);
    if (!path.every(point => within(point, bounds))) return;
    const first = path[0]; const second = path[1]; const last = path[path.length - 1]; const penultimate = path[path.length - 2];
    if (!first || !second || !last || !penultimate || !exits(from, first, second) || !exits(to, last, penultimate)) return;
    let cost = Math.max(0, path.length - 2) * 24;
    for (let index = 1; index < path.length; index += 1) {
      const a = path[index - 1]; const b = path[index];
      if (!a || !b) continue;
      cost += distance(a, b) + overlap(a, b, avoid);
      if (cost >= bestCost || !clear(a, b)) return;
    }
    best = path; bestCost = cost;
  };
  for (const start of starts) for (const end of ends) {
    consider([start, { x: end.x, y: start.y }, end]);
    consider([start, { x: start.x, y: end.y }, end]);
    for (const x of [(start.x + end.x) / 2, ...xs]) consider([start, { x, y: start.y }, { x, y: end.y }, end]);
    for (const y of [(start.y + end.y) / 2, ...ys]) consider([start, { x: start.x, y }, { x: end.x, y }, end]);
  }
  if (best) return best;

  // This fallback is used only when a short elbow cannot route around intervening labels.
  for (const point of [...starts, ...ends]) { xs.add(point.x); ys.add(point.y); }
  const xValues = [...xs].filter(x => x >= bounds.x && x <= bounds.x + bounds.width).sort((a, b) => a - b);
  const yValues = [...ys].filter(y => y >= bounds.y && y <= bounds.y + bounds.height).sort((a, b) => a - b);
  const width = xValues.length; const count = width * yValues.length;
  const costs = new Float64Array(count).fill(Infinity); const previous = new Int32Array(count).fill(-1);
  const closed = new Uint8Array(count); const heap: { index: number; score: number }[] = [];
  const pointAt = (index: number): Point => ({ x: xValues[index % width] ?? 0, y: yValues[Math.floor(index / width)] ?? 0 });
  const indexAt = (point: Point): number => yValues.indexOf(point.y) * width + xValues.indexOf(point.x);
  const targets = new Set(ends.map(indexAt));
  const heuristic = (point: Point) => Math.min(...ends.map(end => distance(point, end)));
  const push = (entry: { index: number; score: number }) => {
    heap.push(entry); let child = heap.length - 1;
    while (child > 0) {
      const parent = Math.floor((child - 1) / 2); const parentEntry = heap[parent];
      if (!parentEntry || parentEntry.score <= entry.score) break;
      heap[child] = parentEntry; child = parent;
    }
    heap[child] = entry;
  };
  const pop = (): { index: number; score: number } | undefined => {
    const first = heap[0]; const last = heap.pop();
    if (last && heap.length) {
      let parent = 0;
      while (parent * 2 + 1 < heap.length) {
        let child = parent * 2 + 1;
        const right = heap[child + 1]; const left = heap[child];
        if (right && left && right.score < left.score) child += 1;
        const entry = heap[child]; if (!entry || entry.score >= last.score) break;
        heap[parent] = entry; parent = child;
      }
      heap[parent] = last;
    }
    return first;
  };
  for (const start of starts) { const index = indexAt(start); costs[index] = 0; push({ index, score: heuristic(start) }); }
  while (heap.length) {
    const next = pop(); if (!next || closed[next.index]) continue;
    const index = next.index; const point = pointAt(index); closed[index] = 1;
    const before = previous[index] ?? -1;
    if (targets.has(index) && before >= 0 && exits(to, point, pointAt(before))) {
      const path: Point[] = []; let current = index;
      while (current >= 0) { path.push(pointAt(current)); current = previous[current] ?? -1; }
      return simplify(path.reverse());
    }
    const column = index % width; const row = Math.floor(index / width);
    const neighbours = [column > 0 ? index - 1 : -1, column + 1 < width ? index + 1 : -1, row > 0 ? index - width : -1, row + 1 < yValues.length ? index + width : -1];
    for (const neighbour of neighbours) {
      if (neighbour < 0 || closed[neighbour]) continue;
      const target = pointAt(neighbour);
      if (before === -1 && !exits(from, point, target)) continue;
      if (targets.has(neighbour) && !exits(to, target, point)) continue;
      if (!clear(point, target)) continue;
      const cost = (costs[index] ?? Infinity) + distance(point, target) + overlap(point, target, avoid);
      if (cost < (costs[neighbour] ?? Infinity)) {
        costs[neighbour] = cost; previous[neighbour] = index; push({ index: neighbour, score: cost + heuristic(target) });
      }
    }
  }
  throw new Error('BPMN flow cannot be routed without crossing an element or label');
}
