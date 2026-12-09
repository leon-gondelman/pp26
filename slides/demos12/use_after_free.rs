// Use after free, written in Rust. Rejected:
//   error[E0382]: borrow of moved value: `p`

fn consume(p: Box<i32>) { }       // takes the box; the box is freed when consume returns

fn main() {
    let p = Box::new(42);         // p owns a new heap cell that holds 42
    consume(p);                   // the box is moved into consume
    println!("{}", *p);           // rejected: p was moved
}
