// Key measurements, in Blender/plan coordinates (x east, y north, z up), metres.
// wall: which wall group the dimension belongs to (hidden with that wall in the dollhouse cutaway).
// tick: 'h' = end ticks in the horizontal plane, 'v' = vertical ticks.
const F = 0.02; // floor-level dims sit just above the boards
export const DIMS = [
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
  // ---- dining
  { a: [0.97, 0.97, 0.78], b: [0.97, 3.27, 0.78], t: 'Table 2,300' },
  { a: [0.995, 3.3, 0.78], b: [1.945, 3.3, 0.78], t: 'Table 950' },
  { a: [1.97, 3.3, 0], b: [1.97, 3.3, 0.765], t: 'Table height 765', tick: 'v', vert: true },
  { a: [1.945, 2.12, F], b: [3.63, 2.12, F], t: 'Table to island 1,685' },
  { a: [0, 1.6, F], b: [0.995, 1.6, F], t: 'Table to doors 995' },
  // ---- family (L-sofa x 1.78-4.78, side sofa x 5.28-6.23, stair dwarf wall at x 7.13)
  { a: [1.78, 4.9, 0.72], b: [4.78, 4.9, 0.72], t: 'Sofa 3,000' },
  { a: [1.73, 4.95, 0.72], b: [1.73, 6.8, 0.72], t: 'Sofa return 1,850' },
  { a: [4.82, 4.95, 0.72], b: [4.82, 5.9, 0.72], t: 'Sofa depth 950' },
  { a: [6.27, 5.84, 0.72], b: [6.27, 8.04, 0.72], t: 'Sofa 2,200' },
  { a: [6.23, 6.9, F], b: [7.13, 6.9, F], t: 'Walkway to stairs 900' },
  { a: [2.45, 8.47, F], b: [5.55, 8.47, F], t: 'Rug 3,100' },
  { a: [2.42, 5.55, F], b: [2.42, 8.45, F], t: 'Rug 2,900' },
  { a: [3.24, 8.52, 0.6], b: [4.94, 8.52, 0.6], t: 'TV unit 1,700' },
  { a: [3.6, 5.9, F], b: [3.6, 9.02, F], t: 'Sofa to TV wall 3,120' },
  { a: [4.4, 2.5, F], b: [4.4, 4.95, F], t: 'Island to sofa 2,450' },
  { a: [7.22, 7.95, 0.96], b: [8.15, 7.95, 0.96], t: 'Stair 930' },
];
