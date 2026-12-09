// Two disjoint halves of one slice. Rejected:
//   error[E0499]: cannot borrow `*v` as mutable more than once at a time

fn halves(v: &mut [i32]) -> (&mut [i32], &mut [i32]) {
    let mid = v.len() / 2;
    (&mut v[..mid], &mut v[mid..])    // two exclusive borrows of v
}

fn main() {}
