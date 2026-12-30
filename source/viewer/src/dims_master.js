// Master bedroom key measurements, in Blender/plan coordinates (x east, y north, z up from the ground floor), metres.
// The first floor is at z 3.30. Bedroom inside faces: x -0.152 (west gable) to 6.528 (bathroom wall),
// y 1.246 (south wall) to 5.694 (north wall). Walk-in robe inside: x 4.358 to 7.088, y 4.429 to 7.782.
// wall: which wall group the dimension belongs to (hidden with that wall in the dollhouse cutaway).
const F = 3.30, G = F + 0.02;
const ceil = (y) => (y >= 2.45 ? 2.175 + (5.694 - y) * Math.tan(15 * Math.PI / 180) : 2.175 + (y - 1.246) * (0.869 / 1.204));
export const MDIMS = [
  { a: [-0.152, 1.42, G], b: [6.528, 1.42, G], t: 'Room 6,680' },
  { a: [0.12, 1.246, G], b: [0.12, 5.694, G], t: 'Room 4,450' },
  { a: [-0.10, 5.62, F], b: [-0.10, 5.62, F + 2.175], t: 'Wall height 2,175', vert: true, wall: 'W' },
  { a: [-0.10, 2.45, F], b: [-0.10, 2.45, F + 3.044], t: 'Peak 3,045', vert: true, wall: 'W' },
  { a: [-0.10, 2.75, F + ceil(2.75) - 0.06], b: [-0.10, 5.55, F + ceil(5.55) - 0.06], t: 'Ceiling slope 15°', wall: 'W' },
  { a: [1.15, 3.50, F + 0.66], b: [2.68, 3.50, F + 0.66], t: 'Queen bed 1,530' },
  { a: [2.74, 3.58, F + 0.66], b: [2.74, 5.61, F + 0.66], t: 'Bed 2,030' },
  { a: [1.93, 1.246, G], b: [1.93, 3.58, G], t: 'Bed to wall 2,330' },
  { a: [0.448, 1.26, F + 2.25], b: [3.448, 1.26, F + 2.25], t: 'Window 3,000', wall: 'S' },
  { a: [0.36, 1.26, F], b: [0.36, 1.26, F + 0.90], t: 'Sill 900', vert: true, wall: 'S' },
  { a: [0.25, 5.68, F + 2.13], b: [1.75, 5.68, F + 2.13], t: 'High window 1,500', wall: 'N' },
  { a: [7.08, 3.47, F + 2.25], b: [7.08, 4.29, F + 2.25], t: 'Door 820', wall: 'E' },
  { a: [5.30, 4.30, F + 2.24], b: [6.10, 4.30, F + 2.24], t: 'Robe opening 800' },
  { a: [4.358, 7.0, F + 2.06], b: [7.088, 7.0, F + 2.06], t: 'Robe 2,730' },
  { a: [5.72, 4.429, G], b: [5.72, 7.782, G], t: 'Robe 3,350' },
  { a: [4.958, 6.4, F + 1.2], b: [6.488, 6.4, F + 1.2], t: 'Between robes 1,530' },
  { a: [6.488, 5.6, F + 0.95], b: [7.088, 5.6, F + 0.95], t: 'Robe depth 600' },
  { a: [5.108, 1.95, F + 0.78], b: [6.508, 1.95, F + 0.78], t: 'Desk 1,400' },
  { a: [5.05, 1.266, F + 0.78], b: [5.05, 1.866, F + 0.78], t: 'Desk depth 600' },
];
