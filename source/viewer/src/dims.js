// Key measurements, in Blender/plan coordinates (x east, y north, z up), metres.
// wall: which wall group the dimension belongs to (hidden with that wall in the dollhouse cutaway).
// tick: 'h' = end ticks in the horizontal plane, 'v' = vertical ticks.
const F = 0.02; // floor-level dims sit just above the boards
const COMMON = [
  // ---- room
  { a: [0, 8.88, 2.92], b: [8.15, 8.88, 2.92], t: 'Family room 8,135' },
  { a: [0, 0.14, 2.92], b: [7.78, 0.14, 2.92], t: 'Kitchen / dining 7,780' },
  { a: [0.14, 0, 2.92], b: [0.14, 9.02, 2.92], t: 'Room length 9,020' },
  { a: [0.1, 9.0 - 0.1, 0], b: [0.1, 8.9, 3.0], t: 'Ceiling 3,000', tick: 'v', vert: true },
  // ---- openings
  { a: [0.04, 3.83, 2.48], b: [0.04, 7.82, 2.48], t: 'Stacker doors 4,000', wall: 'W' },
  { a: [0.04, 7.82, 2.48], b: [0.04, 8.71, 2.48], t: 'Door 900', wall: 'W' },
  { a: [0.04, 0.84, 2.48], b: [0.04, 2.84, 2.48], t: 'Sliding door 2,000', wall: 'W' },
  { a: [0.04, 2.9, 0], b: [0.04, 2.9, 2.4], t: 'Door height 2,400', tick: 'v', vert: true, wall: 'W' },
  { a: [0.53, 8.98, 2.28], b: [2.55, 8.98, 2.28], t: 'Window 2,025', wall: 'N' },
  { a: [5.67, 8.98, 2.28], b: [6.94, 8.98, 2.28], t: 'Window 1,270', wall: 'N' },
  { a: [0.65, 0.04, 2.18], b: [2.4, 0.04, 2.18], t: 'Window 1,750', wall: 'S' },
  { a: [5.19, 0.04, 2.18], b: [6.37, 0.04, 2.18], t: 'Window 1,180', wall: 'S' },
  // ---- kitchen
  { a: [3.63, 2.53, 0.95], b: [6.13, 2.53, 0.95], t: 'Island 2,500' },
  { a: [3.6, 1.5, 0.95], b: [3.6, 2.5, 0.95], t: 'Island depth 1,000' },
  { a: [6.16, 2.15, 0.84], b: [6.16, 2.5, 0.84], t: 'Overhang 350' },
  { a: [3.6, 1.47, 0], b: [3.6, 1.47, 0.92], t: 'Bench height 920', tick: 'v', vert: true },
  { a: [4.2, 0.62, F], b: [4.2, 1.5, F], t: 'Walkway 880' },
  { a: [6.13, 2.0, F], b: [7.16, 2.0, F], t: 'Walkway 1,030' },
  { a: [3.9, 0, 0.95], b: [3.9, 0.62, 0.95], t: 'Bench depth 620' },
  { a: [7.16, 2.3, 0.95], b: [7.78, 2.3, 0.95], t: 'Bench depth 620' },
  { a: [2.93, 0.66, 0.95], b: [7.78, 0.66, 0.95], t: 'Back bench 4,850' },
  { a: [7.14, 0.95, 0.95], b: [7.14, 1.85, 0.95], t: 'Cooktop 900' },
  { a: [5.4, 0.53, 0.95], b: [6.16, 0.53, 0.95], t: 'Double sink 760' },
  { a: [7.0, 2.665, 1.83], b: [7.0, 3.6, 1.83], t: 'Fridge space 935' },
  { a: [2.88, 0.42, 0], b: [2.88, 0.42, 2.4], t: 'Cabinets 2,400', tick: 'v', vert: true },
  { a: [2.93, 0.42, 1.57], b: [4.43, 0.42, 1.57], t: 'Overheads 1,500' },
  { a: [7.76, 2.58, 0.92], b: [7.76, 2.58, 1.55], t: 'Splashback 630', tick: 'v', vert: true, wall: 'E' },
  { a: [7.42, 0.05, 1.6], b: [7.78, 0.05, 1.6], t: 'Overheads 360' },
];
const n = (m) => Math.round(m * 1000).toLocaleString('en-AU');
// dining: everyday 2.3 m table; Christmas 4.3 m (a second 2.0 m table at the north end)
const dining = (L) => [
  { a: [0.97, 0.97, 0.78], b: [0.97, 0.97 + L, 0.78], t: `Table ${n(L)}` },
  { a: [0.995, 1.0 + L, 0.78], b: [1.945, 1.0 + L, 0.78], t: 'Table 950' },
  { a: [1.97, 1.0 + L, 0], b: [1.97, 1.0 + L, 0.765], t: 'Table height 765', tick: 'v', vert: true },
  { a: [1.945, 2.12, F], b: [3.63, 2.12, F], t: 'Table to island 1,685' },
  { a: [0, 1.6, F], b: [0.995, 1.6, F], t: 'Table to doors 995' },
];
// family: L-sofa x 2.6-5.6 (back at y = lb, 1.75 m return on the stairs end), loveseat x 1.6-2.55 from y = lb + 0.95,
// rug, 80" TV on a 2.0 m unit; stair dwarf wall at x 7.13
const lounge = (lb) => [
  { a: [2.6, lb - 0.05, 0.72], b: [5.6, lb - 0.05, 0.72], t: 'Sofa 3,000' },
  { a: [5.65, lb, 0.72], b: [5.65, lb + 1.75, 0.72], t: 'Sofa return 1,750' },
  { a: [2.6, lb, 0.72], b: [2.6, lb + 0.95, 0.72], t: 'Sofa depth 950' },
  { a: [1.55, lb + 0.95, 0.72], b: [1.55, lb + 2.75, 0.72], t: 'Loveseat 1,800' },
  { a: [5.6, lb + 1.2, F], b: [7.13, lb + 1.2, F], t: 'Walkway to stairs 1,530' },
  { a: [2.3, lb + 2.35, F], b: [5.3, lb + 2.35, F], t: 'Rug 3,000' },
  { a: [3.1, 8.52, 0.6], b: [5.1, 8.52, 0.6], t: 'TV unit 2,000' },
  { a: [3.215, 8.98, 1.95], b: [4.985, 8.98, 1.95], t: 'TV 80" (1,770 wide)', wall: 'N' },
  { a: [4.1, lb + 0.4, 1.1], b: [4.1, 8.98, 1.1], t: `Eyes to screen ${n(8.98 - lb - 0.4)}` },
  { a: [3.6, lb + 0.95, F], b: [3.6, 9.02, F], t: `Sofa to TV wall ${n(9.02 - lb - 0.95)}` },
  { a: [4.4, 2.5, F], b: [4.4, lb, F], t: `Island to sofa ${n(lb - 2.5)}` },
  { a: [7.22, 7.95, 0.96], b: [8.15, 7.95, 0.96], t: 'Stair 930' },
];
export const DIMS = [...COMMON, ...dining(2.30), ...lounge(5.15)];   // everyday: lounge set back
export const XDIMS = [...COMMON, ...dining(4.30), ...lounge(6.00)];  // Christmas
