// A wrong implementation behind the same signature: the two parts share the element at index mid.
// Accepted by the compiler, like halves.rs. The program prints the two lengths, 3 and 2, for a slice of 4.
use std::slice::from_raw_parts_mut;

fn halves(v: &mut [i32]) -> (&mut [i32], &mut [i32]) {
    let n = v.len();
    let mid = n / 2;
    let p = v.as_mut_ptr();
    // SAFETY: (false) [0, mid + 1) and [mid, n) overlap
    unsafe {
        (from_raw_parts_mut(p, mid + 1),
         from_raw_parts_mut(p.add(mid), n - mid))
    }
}

fn main() {
    let mut v = [1, 2, 3, 4];
    let (a, b) = halves(&mut v);      // two exclusive references to v[2]
    println!("{} {}", a.len(), b.len());
}
