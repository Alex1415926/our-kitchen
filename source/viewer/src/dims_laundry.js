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
  { a: [8.46, 2.925, 0], b: [8.46, 2.925, 0.9], t: 'Vanity height 900', tick: 'v', vert: true },
  { a: [8.62, 1.0, F], b: [8.62, 1.995, F], t: 'Toilet space 1,000' },
  { a: [8.44, 2.7, F], b: [9.367, 2.7, F], t: 'Walkway 925' },
  { a: [9.30, 1.04, 1.9], b: [9.30, 1.72, 1.9], t: 'Washer/dryer tower 680' },
  { a: [9.33, 1.72, 0.95], b: [9.33, 3.62, 0.95], t: 'Laundry bench 1,900' },
  { a: [9.367, 3.3, 0.95], b: [9.987, 3.3, 0.95], t: 'Bench depth 620' },
  { a: [9.40, 2.02, 0.88], b: [9.40, 2.02, 0.58], t: 'Tub depth 300', tick: 'v', vert: true },
  { a: [9.86, 0.20, 1.36], b: [9.86, 0.90, 1.36], t: 'Towel rail 700' },
  { a: [9.60, 0.03, 0], b: [9.60, 0.03, 0.45], t: 'Step 450', tick: 'v', vert: true },
  { a: [8.50, 3.6, 2.16], b: [9.32, 3.6, 2.16], t: 'Door 820', wall: 'N' },
];
