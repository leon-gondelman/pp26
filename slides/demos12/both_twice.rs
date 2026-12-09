// One variable borrowed exclusively twice in the arguments of one call. Rejected:
//   error[E0499]: cannot borrow `x` as mutable more than once at a time

fn both(p: &mut i32, q: &mut i32) {
    *p = 1;                       // a write through the first parameter
    *q = 2;                       // a write through the second
}

fn main() {
    let mut x = 42;
    both(&mut x, &mut x);         // the first reference waits while the second is made
}
