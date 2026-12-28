// Bath / laundry key measurements, in Blender/plan coordinates (x east, y north, z up), metres.
// Room inside faces: x 7.89 (kitchen side) to 9.987 (bed 3 side), y 0 (window wall) to 3.62 (hall wall).
// wall: which wall group the dimension belongs to (hidden with that wall in the dollhouse cutaway).
const F = 0.02;
export const LDIMS = [
  { a: [7.89, 3.5, 2.92], b: [9.987, 3.5, 2.92], t: 'Room 2,097' },
  { a: [8.0, 0, 2.92], b: [8.0, 3.62, 2.92], t: 'Room 3,620' },
  { a: [9.95, 0.05, 0], b: [9.95, 0.05, 3.0], t: 'Ceiling 3,000', tick: 'v', vert: true },
  { a: [8.95, 0, F], b: [8.95, 1.0, F], t: 'Shower 1,000' },
  { a: [8.75, 1.0, 2.05], b: [9.39, 1.0, 2.05], t: 'Shower opening 640' },
  { a: [7.94, 0.04, 2.18], b: [9.11, 0.04, 2.18], t: 'Window 1,170', wall: 'S' },
  { a: [8.46, 1.995, 0.93], b: [8.46, 2.895, 0.93], t: 'Vanity 900' },
  { a: [8.41, 2.925, 0], b: [8.41, 2.925, 0.9], t: 'Vanity height 900', tick: 'v', vert: true },
  { a: [7.89, 2.95, 0.93], b: [8.39, 2.95, 0.93], t: 'Vanity depth 500' },
  { a: [9.25, 1.0, F], b: [9.25, 1.94, F], t: 'Toilet space 940' },
  { a: [7.89, 1.47, 0.45], b: [9.327, 1.47, 0.45], t: 'In front of toilet 1,440' },
  { a: [8.39, 2.45, F], b: [9.367, 2.45, F], t: 'Walkway 975' },
  { a: [7.89, 3.28, F], b: [9.287, 3.28, F], t: 'In front of washer 1,400' },
  { a: [9.30, 2.94, 1.9], b: [9.30, 3.62, 1.9], t: 'Washer/dryer tower 680' },
  { a: [9.33, 1.94, 0.95], b: [9.33, 2.94, 0.95], t: 'Laundry bench 1,000' },
  { a: [9.367, 2.1, 0.95], b: [9.987, 2.1, 0.95], t: 'Bench depth 620' },
  { a: [9.60, 2.63, 0.88], b: [9.60, 2.63, 0.58], t: 'Tub depth 300', tick: 'v', vert: true },
  { a: [9.86, 0.20, 1.36], b: [9.86, 0.90, 1.36], t: 'Towel rail 700' },
  { a: [9.60, 0.03, 0], b: [9.60, 0.03, 0.45], t: 'Step 450', tick: 'v', vert: true },
  { a: [8.52, 3.6, 2.2], b: [9.34, 3.6, 2.2], t: 'Door 820', wall: 'N' },
  { a: [8.46, 3.6, 0], b: [8.46, 3.6, 2.11], t: 'Door 2,100 high', tick: 'v', vert: true, wall: 'N' },
];
