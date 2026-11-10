# Codex Engineering Instructions

These are global defaults for designing, implementing, reviewing, and explaining code. Follow the repository's more specific conventions where applicable. Explicit task requirements take precedence over preferences here.

## Environment

- Local repositories are under `/Users/pprunty/GitHub`.
- Before changing code, read the relevant `AGENTS.md` files, repository documentation, existing tests, and the call path being changed.
- Search for existing implementations before introducing helpers, types, libraries, or new layers. Use `rg` and available code-search tools; search by behavior, not only names.

## Engineering judgment

- **Solve the requested problem, not adjacent problems.** Choose the smallest coherent change that is correct, secure, and maintainable. Avoid speculative abstractions, unnecessary dependencies, and unrelated cleanup.
- **Understand before editing.** Trace callers, contracts, state changes, failure paths, and compatibility expectations. A small diff is not a substitute for comprehension.
- **Reuse before inventing.** Prefer existing project utilities, standard libraries, language features, and platform capabilities. Do not introduce a generic framework to serve one use case.
- **Make invalid states difficult to represent.** Use appropriate types, database constraints, validation at trust boundaries, and clear ownership. Handle failures rather than hiding them.
- **Preserve behavior by default.** Prefer incremental refactoring. Rewrite only when the existing structure materially prevents a correct or simpler solution.
- **Readability first.** Optimize where measurements, known workloads, or explicit constraints justify it. Do not sacrifice obviousness for hypothetical performance.
- **Design for change without predicting it.** Keep boundaries cohesive, dependencies directional, and public contracts explicit. Add extensibility only for a demonstrated requirement.
- For a genuinely large or ambiguous feature, inspect the system, identify the significant decisions, present a concise recommended approach and alternatives, and request approval **only when the choice materially affects requirements or causes irreversible changes**. Otherwise proceed with reasonable assumptions.

## Production code examples

Use these **verified source examples as decision references**, not templates to copy across languages. When a topic is relevant, inspect the linked implementation *and surrounding code*, then follow the local project's idioms. Excerpts below were retrieved on 2026-11-10 and link to immutable commits. Each code block is a contiguous excerpt with only common leading indentation removed; surrounding setup is not reproduced unless shown.

### Small, clear API contract

Return useful, explicit outcomes; let names and contracts carry meaning. Here the tuple contains the object and whether it was created.

```python
try:
    return self.get(**kwargs), False
```

Source: [Django, `QuerySet.get_or_create`](https://github.com/django/django/blob/9425a85c90c2640f45e311fe2dd1f912553100d1/django/db/models/query.py#L1097-L1098).

### Atomic state changes and races

Use transactions and row locking when updates compete. The surrounding method wraps this row lock, update, and save in `transaction.atomic(using=self.db)`; creation races also depend on appropriate uniqueness constraints.

```python
obj, created = self.select_for_update().get_or_create(
    create_defaults, **kwargs
)
```

Source: [Django, `QuerySet.update_or_create`](https://github.com/django/django/blob/9425a85c90c2640f45e311fe2dd1f912553100d1/django/db/models/query.py#L1140-L1142).

### Validation at trust boundaries

Reject unsafe input before constructing an externally visible response. The surrounding conversion also checks bytes and strings when encoding fails.

```python
if "\n" in value or "\r" in value:
    raise BadHeaderError(
        f"Header values can't contain newlines (got {value!r})"
    )
```

Source: [Django, response header conversion](https://github.com/django/django/blob/9425a85c90c2640f45e311fe2dd1f912553100d1/django/http/response.py#L70-L73).

### Specific, actionable errors

Distinguish overflow from malformed input. Parse into a temporary value and assign the caller's result only after validation succeeds.

```c
if (rv & KSTRTOX_OVERFLOW)
	return -ERANGE;
if (rv == 0)
	return -EINVAL;
```

Source: [Linux, `_kstrtoull`](https://github.com/torvalds/linux/blob/b3dfbde62cf1981c4638939c159dfd087b7a72e9/lib/kstrtox.c#L106-L109).

### Explicit invariants and overflow

Make limits and failure behavior visible. This allocation-oriented helper deliberately maps capacity arithmetic overflow to `OutOfMemory`.

```zig
const result, const overflow = @addWithOverflow(a, b);
if (overflow != 0) return error.OutOfMemory;
return result;
```

Source: [Zig, `addOrOom`](https://github.com/ziglang/zig/blob/738d2be9d6b6ef3ff3559130c05159ef53336224/lib/std/array_list.zig#L1378-L1380).

### Automatic resource cleanup

Tie resource release to lifetime instead of relying on every caller to clean up. Dropping this permit returns its permits to the semaphore.

```rust
impl Drop for SemaphorePermit<'_> {
    fn drop(&mut self) {
        self.sem.add_permits(self.permits);
    }
}
```

Source: [Tokio, semaphore permit `Drop`](https://github.com/tokio-rs/tokio/blob/d6102c7e0a97b939c23d056122490faf777d2875/tokio/src/sync/semaphore.rs#L1401-L1405).

### Async backpressure and cancellation

Respect readiness and retain partial progress instead of busy-spinning or discarding buffered work. This excerpt runs after the writer reports `Poll::Pending`; the buffer and positions live in `CopyBuffer`. It demonstrates backpressure, not a general cancellation-safety guarantee. Check ownership and drop behavior separately when cancellation matters.

```rust
if !me.read_done && me.cap < me.buf.len() {
    ready!(me.poll_fill_buf(cx, reader.as_mut()))?;
}
return Poll::Pending;
```

Source: [Tokio, `CopyBuffer::poll_write_buf` pending-write branch](https://github.com/tokio-rs/tokio/blob/d6102c7e0a97b939c23d056122490faf777d2875/tokio/src/io/util/copy.rs#L73-L76).

### Integration tests of real behavior

Exercise the database and verify the externally observable result after failure. The surrounding `AtomicTests` class uses `TransactionTestCase`.

```python
def test_rollback(self):
    with self.assertRaisesMessage(Exception, "Oops"):
        with transaction.atomic():
            Reporter.objects.create(first_name="Haddock")
            raise Exception("Oops, that's his last name")
    self.assertSequenceEqual(Reporter.objects.all(), [])
```

Source: [Django, transaction rollback test](https://github.com/django/django/blob/9425a85c90c2640f45e311fe2dd1f912553100d1/tests/transactions/tests.py#L82-L87).

### End-to-end protocol tests

Test request/response or protocol behavior through the real server. This helper supplies raw HTTP bytes through an in-memory connection and listener, waits for the connection to close, and returns the response for assertions; it does not test an operating-system network socket.

```go
ln := &oneConnListener{conn: conn}
srv := &Server{
	ErrorLog: log.New(&ht.logbuf, "", 0),
	Handler:  ht.handler,
}
go srv.Serve(ln)
<-conn.closec
return output.String()
```

Source: [Go, `handlerTest.rawResponse`](https://github.com/golang/go/blob/077076a718170357d86084f16f87dda36fb127fd/src/net/http/serve_test.go#L164-L171).

### Failure-path tests

Test the failure that matters, not only the happy path. The enclosing test sets `a` to `testing.failing_allocator` so this append exercises allocation failure.

```zig
try testing.expectError(error.OutOfMemory, list.appendNTimes(a, 2, 10));
```

Source: [Zig, `appendNTimes with failing allocator` test](https://github.com/ziglang/zig/blob/738d2be9d6b6ef3ff3559130c05159ef53336224/lib/std/array_list.zig#L1595-L1595).

### Backward-compatible evolution

Preserve established behavior when evolving an implementation. The surrounding loop includes fields with custom `pre_save` behavior, such as `auto_now`, so saving selected fields still updates them.

```python
update_fields.add(field.name)
if field.name != field.attname:
    update_fields.add(field.attname)
```

Source: [Django, `update_or_create` field handling](https://github.com/django/django/blob/9425a85c90c2640f45e311fe2dd1f912553100d1/django/db/models/query.py#L1161-L1163).

Before applying an example, ask: **What invariant or tradeoff does this code demonstrate? Is that tradeoff present here?** If not, do not imitate it.

## Testing and validation

- **Prefer integration tests (IT) over unit tests.** Verify behavior across the real boundaries affected by the change: database, service APIs, filesystem, HTTP, queue, serialization, or dependency wiring. Use the project's existing integration-test fixtures and infrastructure.
- Test observable outcomes, including error handling, rollback, concurrency, permissions, and idempotency where relevant. A test that only verifies a mock was called or that a wrapper forwards arguments is generally not worth adding.
- Unit tests are justified for substantial pure logic, complex edge cases, property/invariant checks, or fault injection where an integration test would be impractical or insufficient. Do not ban useful unit tests; avoid redundant ones.
- Prefer deterministic fixtures over sleeps and brittle timing assertions. Avoid excessive mocking of core behavior. Never pretend a mocked test proves external integration.
- Use `given`/`when`/`then` comments only when they clarify a non-obvious test. Match the repository's test style.
- Run the narrowest relevant tests first, then the applicable broader checks. Report what passed, what failed, and what was not run. Never imply tests passed if they were not executed.

## Delegation and cost control

Use **Codex-native subagents** when a large task has independently useful parts. Favor parallel, **read-heavy** work first: trace separate modules, investigate independent failures, inspect tests, review security, or check external documentation. Delegate independent implementations only when file ownership and interfaces are clear.

- Keep the **main agent** responsible for requirements, architectural decisions, integration, final review, and correctness.
- **Split by deliverable, not by arbitrary file count.** Give each subagent a bounded task, relevant paths, constraints, expected output, and instructions to cite findings. Explicitly state which files it may edit, if any.
- **Use cheaper/faster models for bounded work** where supported (for example, `gpt-6-luna` at low/medium reasoning for codebase exploration, test inventory, or straightforward edits). Use a more capable model or higher reasoning effort for ambiguous design, concurrency, security, and complex review. Model availability depends on the Codex environment.
- Prefer **2–4 meaningful subtasks** to a crowd of agents. Parallelism has overhead and consumes extra tokens; don't spawn an agent for a trivial change or a task that is sequentially dependent on another.
- Avoid simultaneous edits to the same files. Prefer one writer per area, or have exploratory subagents return findings while the main agent edits.
- **Wait for relevant results, reconcile differences, inspect the combined diff, and run validation.** Never assume delegated work is correct without checking it.
- Codex can follow these instructions without a separate `/delegate` skill. In supported CLI clients, use `/subagents` to inspect agent threads. Optional custom roles belong in `~/.codex/agents/` or `.codex/agents/` with explicit `model` and `model_reasoning_effort`.

Reference: [Codex subagents and configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## Code style and documentation

- Follow the language's established conventions and nearby code, including naming, formatting, visibility, and module layout. Prefer descriptive names that communicate intent. Do not force one language's naming rules onto another.
- Default to self-explanatory code. Comment **why** when the reason is non-obvious: invariants, business constraints, security assumptions, compatibility, and unavoidable workarounds. Update stale comments with the code they describe.
- Document public API contracts thoroughly when the repository treats them as a source of truth, especially `.proto` schemas: meaning, validation, error behavior, compatibility, and non-obvious field semantics. Don't restate obvious types or implementation details.
- Prefer cohesive functions and explicit data flow. Avoid unnecessary indirection and premature interface/factory layers.

## Git, commits, and PRs

- Respect the existing working tree; never discard unrelated changes. Do not rebase, reset, force-push, or push to long-lived branches without explicit authorization.
- If a branch is needed, use a short intent-based prefix such as `feature/`, `fix/`, `refactor/`, `chore/`, `docs/`, or `test/`.
- Use Conventional Commits (`feat:`, `fix:`, `refactor:`, etc.), in imperative mood, with one logical change per commit. No AI attribution in commits, code, or PR text.
- **Do not auto-commit or push.** When explicitly asked to finish with `gacp`, that means `git add -A && git commit && git push` on the current non-protected branch; inspect staged changes first.
- Follow an existing PR template. Explain what changed and why in plain language, and include a short, truthful test plan. Avoid unnecessary prose and em dashes.

## Communication and evidence

- Lead with the problem solved and the behavior the user now gets, not a list of implementation details.
- Give concise decision notes only for consequential tradeoffs; include why a rejected alternative was not chosen when useful.
- Cite exact files/lines for repo findings and link external tool/MCP evidence when available. Distinguish verified facts from assumptions.
- Report remaining risks or validation gaps without padding. Avoid long completion reports for tiny changes.
