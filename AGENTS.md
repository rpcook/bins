# Bin Collection Reminder — Agent Guidance

## Project purpose

A Raspberry Pi application that retrieves household bin collection dates and uses RGB LEDs to indicate upcoming collections. A physical button provides user control.

The application is already functional. The goal is to improve maintainability, reliability and testability while preserving existing behaviour.

## Architectural principles

- Keep core collection and indicator logic independent of GPIO, HTTP, threading and other infrastructure.
- Use explicit dependencies rather than global state or service-locator patterns.
- Keep the scheduler generic: it schedules work but knows nothing about bins, LEDs or application components.
- Keep council website scraping and HTML parsing isolated behind a clear interface.
- Keep hardware-specific code isolated and replaceable with mocks for testing.
- Prefer straightforward Python and small abstractions over frameworks or unnecessary complexity.

## Refactoring rules

- Preserve existing user-visible behaviour unless a change is explicitly agreed.
- Refactor incrementally, in small reviewable stages.
- Do not perform a wholesale rewrite.
- Do not remove functionality simply because it is awkward to refactor.
- Do not introduce unnecessary dependencies.
- Do not change GPIO pin assignments or electrical behaviour without explicit justification.
- Keep the Raspberry Pi implementation as the primary target.
- Explain architectural decisions and non-obvious changes.

## Testing

- Add tests alongside extracted functionality.
- Use fixtures for saved council website HTML.
- Mock network requests and hardware interactions.
- Avoid tests that require physical GPIO hardware or live external services.
- Run the full test suite after each stage.
- Report any tests that cannot be run and explain why.

## Review priorities

1. Behavioural correctness.
2. Reliability and safe shutdown.
3. Testability.
4. Maintainability and clear dependencies.
5. Simplicity and readability.

Do not merge changes into main. Work on a separate branch and present changes for human review.
