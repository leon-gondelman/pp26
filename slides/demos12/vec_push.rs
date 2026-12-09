// A reference into a vector, and a push while the reference is still used. Rejected:
//   error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable

fn main() {
    let mut v = vec![1, 2, 3];    // a growable array on the heap
    let f = &v[0];                // f points into the array
    v.push(4);                    // push may move the array to a larger block
    println!("{}", f);            // f would point into the old block
}
