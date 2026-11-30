# Language specification — exploratory draft

Only native compilation, C-like direction and portable library abstractions are established. All syntax below is illustrative.

## Example

```c
fn main() {
    for (message in Message
        .where(is_read: false)
        .select(sender, subject)
        .limit(20)) {
        screen.println(message.subject);
    }
}
```

## Proposed semantics
- Statically typed values, explicit fixed-width integer types, functions, structs and control flow.
- Distinguish local values from remote query descriptors, cursors and streamed values.
- Query construction should not implicitly fetch an entire collection. Iteration fetches bounded batches; projection avoids downloading unused fields.
- Key/value access supports explicit bounded reads for large values.
- Avoid hidden network operations on ordinary field access.
- Define errors, end-of-stream and resource release explicitly.

## Open design questions
Grammar, integer defaults and overflow, string encoding and ownership, allocation strategy, pointer safety, calling conventions, modules, generics, nullability, error handling, concurrency and event syntax remain undecided. Determine whether query expressions are language primitives or typed library constructs. Define portable semantics independently of CPU width and byte order.

## Validation
Maintain executable examples and compiler tests for each agreed feature; test generated native code in an emulator and on hardware. Do not claim syntax compatibility before a grammar and implementation exist.
