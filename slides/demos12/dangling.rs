// A dangling reference, with the reference passed through a function. Rejected:
//   error[E0597]: `x` does not live long enough

fn same<'a>(p: &'a i32) -> &'a i32 { p }   // returns its argument

fn main() {
    let r = { let x = 42; same(&x) };      // x is gone at the closing brace
    println!("{}", *r);                    // r would point to x
}
