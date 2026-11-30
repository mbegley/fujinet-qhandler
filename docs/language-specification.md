# Fuji language specification — draft 0.1

Status: agreed initial design direction, not a validated grammar or implemented compiler. Examples are illustrative. Native compilation is mandatory; detailed semantics and ABI remain provisional.

## 1. Lexical syntax
Identifiers are case-sensitive, begin with a letter or underscore and continue with letters, digits or underscores. No language-imposed length limit or type sigils. Newlines terminate complete statements; semicolons optionally separate statements (and delimit C-style for clauses). Indentation is not significant. A syntactically incomplete expression, open grouping or leading member-chain dot continues across lines. Comments use // and /* ... */. Blocks use do/end or { } as equivalent delimiters. Conditional arms share a closing end in keyword form; braced arms each close before elsif/else.

```fuji
import system.console
function main() do
    var greeting = "Hello, world!"
    for i in 1..10 do
        console.println(greeting)
    end
end
```

## 2. Types and declarations
Strong static typing with inference; no runtime type tags required. Inferred types remain fixed. Unannotated integer literals default to int16 when representable; larger literals require an appropriate context or explicit type (provisional). bool, uint8/int8, uint16/int16, uint32/int32, char, string and void are initial types. bool and char occupy one byte; integers occupy their named widths. Character encoding is target-aware. Floating point, fixed point and 64-bit types are extensions.

```fuji
var counter: uint8 = 0
var temperature: int16 = -12
var population: uint32 = 8000000
var name = "Fuji"
var enabled = true
const SCREEN_WIDTH = 320
const SCREEN_MEMORY: uint16 = 0x4000
```

Safe widening conversions are implicit; potentially lossy narrowing requires explicit conversion, e.g. uint8(value), proposed checked by default. Overflow, promotion, signedness and division semantics need formal definition independent of backend. Constants are compile-time values where possible.

## 3. Operators
Arithmetic + - * / %, comparison == != < > <= >=, logical and/or/not (aliases && || !), bitwise & | ^ ~, shifts << >>, assignment = += -= *= /=, inclusive range .. and exclusive range ... . Logical operations short-circuit. Precedence and associativity to be specified; parentheses disambiguate.

## 4. Control flow
```fuji
if temperature > 30 do
    fan.start()
elsif temperature < 10 do
    heater.start()
else
    fan.stop()
    heater.stop()
end

if temperature > 30 {
    fan.start()
} else {
    fan.stop()
}

case command do
    when "open" do
        open_message()
    end
    when "quit" do
        exit()
    end
    else do
        console.println("Unknown command")
    end
end
```
Cases do not fall through.

```fuji
while counter < 100 do
    counter += 1
end
until keyboard.available() do
    update_display()
end
repeat do
    process_input()
end until finished
loop do
    process_events()
end
for i in 0..255 do
    process(i)
end
for i in 100..0 step -5 do
    process(i)
end
for (var i = 0; i < 100; i += 1) do
    process(i)
end
```
All loops support break and continue. Range iteration must terminate correctly even at the maximum representable counter value.

## 5. Collections and enumerators
```fuji
var scores: uint16[5] = [100, 200, 300, 400, 500]
scores[0] = 150
for score in scores do
    console.println(score)
end
scores.each(score) do
    console.println(score)
end
scores.each_with_index(score, index) do
    console.println(index, score)
end
var total = scores.reduce(0, sum, score) do
    sum + score
end
10.times(i) do
    console.println(i)
end
```
Block parameter names in these enumerator calls are lexical bindings, not ordinary evaluated arguments. Proposed operations: each, each_with_index, map, select, reject, reduce, find, any, all, count, times. Value-producing blocks yield their final expression; conditional expressions may yield values. Initially use statically resolved intrinsics or library operations rather than general closures.

```fuji
scores
    .select(score) do
        score > 200
    end
    .map(score) do
        score * 2
    end
    .each(score) do
        console.println(score)
    end
```
Sequence-producing operations should be lazy and fused where possible, without intermediate arrays. Explicit to_array() materializes a result subject to memory limits. Indexing is zero-based.

## 6. Functions, scope and aggregate types
```fuji
function add(a: int16, b: int16): int16 do
    return a + b
end
function increment(ref value: uint16) do
    value += 1
end
function draw_box(x: uint8, y: uint8, width: uint8,
                  height: uint8, color: uint8 = 1) do
    // implementation
end
draw_box(x: 10, y: 20, width: 40, height: 30, color: 2)
```
Omitted return type means void. Named and default arguments resolve at compile time. Explicit ref parameters avoid copying large values. Lexical block scope, module globals and static function-local storage are supported; nonoverlapping lifetimes may share storage.

```fuji
function next_id(): uint16 do
    static var counter: uint16 = 0
    counter += 1
    return counter
end
struct Point do
    x: uint8
    y: uint8
end
var position = Point(x: 80, y: 100)
position.x += 1
enum Direction: uint8 do
    north
    south
    east
    west
end
var heading = Direction.north
```
No required inheritance, virtual tables or runtime type metadata.

## 7. Strings and memory
```fuji
var username: string[32]
var subject: string[80]
username = "Fred"
console.println(username.length, username.capacity)
const WELCOME = "Welcome to Fuji!"
```
Fixed-capacity strings have variable content length; literals can reside in static memory. Unbounded string types in remote schemas describe remote values, not local allocations. Local dynamic strings and heap allocation are deferred. String ownership, encoding, overflow and representation remain open. Large remote values use bounded readers.

## 8. Local and remote storage
Storage location is independent of logical value type. Local is default; remote declarations bind typed handles to FujiNet-managed data.
```fuji
var counter: uint32 = 0
local var cursor_position: uint8 = 0
remote var total_messages: uint32
    at kv("mail", "total_messages")
remote var username: string[64]
    at kv("settings", "username")
var count = total_messages.read()
total_messages.write(count + 1)
total_messages.increment(1000)
```
Explicit read/write avoids accidental SIO traffic. Atomic remote operations such as increment are proposed service capabilities, not read-modify-write on the host. Bindings are descriptors, not compile-time fetches.

## 9. Remote models and queries
```fuji
remote model Message at database("mail", "messages") do
    id: uint32
    sender: string
    recipient: string
    subject: string
    body: string
    received_at: uint32
    is_read: bool
end
var messages = Message
    .where(is_read: false)
    .order(received_at: descending)
    .limit(20)
messages.each(message) do
    console.println(message.subject)
end
var recent = Message
    .where(Message.received_at > yesterday)
    .select(Message.id, Message.subject)
    .order(Message.received_at)
```
Queries are descriptors until executed; supported predicates compile to parameterized SQL. Remote where/select projection differs from local block-based filtering. Fetch bounded batches, project needed fields, and release cursors on completion or early exit. Nullability, errors, schema mapping and query expression typing remain open.

## 10. Remote metadata and navigation
Applications should inspect and navigate remote data without retrieving its payload. Standard metadata is cached locally when available; operations should not require SIO for every access.

| Property | Meaning |
|---|---|
| count | Number of elements, when known |
| index | Current zero-based cursor position |
| empty | Whether collection is empty |
| first / last | Retrieve first/last element without moving cursor |
| current | Retrieve current element |
| size | Logical byte size, where applicable |
| version | Change generation |
| at_start / at_end | Cursor boundary status |
| metadata_valid / metadata_age | Cache validity and age |

```fuji
foo.index(100)
foo.next()
foo.previous()
foo.first()
foo.last()
foo.rewind()
var element = foo[42]
var current = foo.current
foo.refresh_metadata()
```
index(x) sets position; first()/last() navigate while first/last properties retrieve. Random access does not change cursor. Navigation can be local when metadata permits, deferring payload fetch. Exact behavior at empty collections, invalid indices and end-of-stream is to be specified. Ordered SQL results need deterministic ordering (including tie-breakers). Sequential streams and unordered key/value collections expose only supported capabilities.

Illustrative packed descriptor: handle uint16, count uint32, index uint32, size uint32, version uint32, capability flags uint16, status flags uint8 = 21 bytes, excluding buffers and runtime overhead. Not a frozen wire layout. Arbitrary filtered SQL counts may be expensive; compute asynchronously and expose unknown/stale status rather than treating unknown as zero. Define consistency when inserts/deletes change positions; consider snapshot versus live cursors. Invalidate metadata on change generation notifications; recover missed notifications via status reconciliation.

Non-collection metadata includes body.length/encoding, image.width/height/format/size and file.size/modified_at where applicable. Metadata, navigation and retrieval are separate operations; properties retrieving elements may perform I/O.

## 11. Asynchronous requests and events
```fuji
var request = async Message.where(is_read: false).count()
while not request.ready() do
    process_keyboard()
    update_display()
end
var unread_count = request.result()
// Alternative: var unread_count = await request

on mail.received(event) do
    refresh_message_index()
end
on messages.changed(event) do
    messages.refresh_metadata()
    update_message_count(messages.count)
end
```
Use explicit request handles and cooperative dispatch, not threads or stackful coroutines. Distinguish request completion from unsolicited events. Atari SIO PROCEED can signal pending events; service-level dispatch identifies the request/service. Interrupt handler sets a flag; ordinary code performs I/O. Existing network signaling is a starting point, not proof that new database services are implemented. Define error, cancellation, timeout and request lifetime semantics.

## 12. Target resource constraints
6502 hardware stack is 256 bytes at $0100–$01FF, shared with OS/interrupts; JSR uses two bytes. Prefer static frames for nonrecursive functions, registers or static argument slots where safe, and software stack when required. Analyze call graph and reject unmarked direct/mutual recursion. Recursion is a later feature, explicitly declared:
```fuji
@max_depth(16)
recursive function traverse(node: uint16) do
    // tree traversal
end
```
Depth bounds must be enforced or verified. Optimize tail recursion where possible. Account for reentrancy and interrupt stack use; static frames cannot be blindly reused across concurrent invocations. Report code, static data, globals, buffers, estimated hardware stack and software stack budgets. ABI and exact memory placement are target-specific; no universal 6502 stack budget is assumed. Z80 and later backends preserve language semantics.

## 13. Modules and platform escape hatches
```fuji
import system.console
import system.keyboard
import system.graphics
import fuji.database
import fuji.kv
import atari.antic

@if target.platform == "atari8" do
    import atari.pokey
@end

asm 6502 do
    LDA #0
    STA $D01A
end
```
Conditional compilation and inline assembly are extensions. Define assembly clobbers, memory effects and ABI before optimization. Portable APIs are preferred; hardware-specific features remain accessible.

## 14. Example: email browser
```fuji
import system.console
import system.keyboard
import fuji.database

const PAGE_SIZE = 20
remote model Message at database("mail", "messages") do
    id: uint32
    sender: string
    subject: string
    body: string
    received_at: uint32
    is_read: bool
end

function show_index(page: uint16) do
    console.clear()
    var messages = Message
        .select(Message.id, Message.sender, Message.subject)
        .order(Message.received_at, descending)
        .offset(uint32(page) * PAGE_SIZE)
        .limit(PAGE_SIZE)
    messages.each(message) do
        console.println(message.sender, ": ", message.subject)
    end
end

function show_message(id: uint32) do
    var message = Message.find(id)
    console.println("From: ", message.sender)
    console.println("Subject: ", message.subject)
    message.body.chunks(128).each(chunk) do
        console.print(chunk)
    end
end

function main() do
    var page: uint16 = 0
    show_index(page)
    loop do
        var key = keyboard.read()
        case key do
            when 'n' do
                page += 1
                show_index(page)
            end
            when 'p' do
                if page > 0 do
                    page -= 1
                    show_index(page)
                end
            end
            when 'r' do
                show_index(page)
            end
            when 'q' do
                break
            end
        end
    end
end
```
Illustrative only; production paging requires bounds, stable ordering and error handling.

## 15. Implementation scope and open questions
Initial compiler: variables/constants, static inference, integer arithmetic, functions/ref parameters, conditionals, loops, both block styles, fixed arrays, structs/enums, fixed-capacity strings and basic enumerators. Later: lazy chaining, remote variables/models/metadata, async, recursion, dynamic allocation, floating point, general closures and generics. Design grammar to accommodate extensions without requiring their implementation now.

Formal grammar, block binding disambiguation, operator precedence, integer overflow, string ownership/encoding, module resolution, error handling, nullability, cursor consistency and ABI remain to be specified. Maintain parser/type-checker tests, native emulator smoke tests and hardware validation. No syntax compatibility claim until implemented.

## 16. Design principles
- Optimize for the programmer at compile time and the machine at runtime.
- Prefer compile-time computation, static inference and predictable resources.
- Make expensive allocation and remote I/O visible.
- Avoid mandatory heap, garbage collector and runtime type information.
- Iterate without requiring collections to fit in host memory.
- Inspect and navigate remote data without retrieving payloads.
- Preserve portability and hardware-specific optimization.
- Favor readable expressive syntax over needless terseness.
- Generate native machine code.
