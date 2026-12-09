// The same function behind the same signature, written with raw pointers. Accepted; prints [10, 2, 30, 4].
use std::slice::from_raw_parts_mut;

fn halves(v: &mut [i32]) -> (&mut [i32], &mut [i32]) {
    let n = v.len();
    let mid = n / 2;
    let p = v.as_mut_ptr();           // a raw pointer to the first element: no loan in its type
    // SAFETY: [0, mid) and [mid, n) are disjoint and inside v
    unsafe {
        (from_raw_parts_mut(p, mid),
         from_raw_parts_mut(p.add(mid), n - mid))
    }
}

fn main() {
    let mut v = [1, 2, 3, 4];
    let (a, b) = halves(&mut v);      // checked against the signature only
    a[0] = 10;
    b[0] = 30;
    println!("{:?}", v);
}
