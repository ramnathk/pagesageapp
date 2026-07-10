# Code Style & Conventions for PageSage

## General

- **Line length**: 100 characters max
- **Indentation**: 2 spaces
- **Quotes**: Single quotes for strings
- **Semicolons**: Consistent with project (prefer without in Svelte)

## TypeScript/JavaScript

- **Type annotations**: Always for function signatures and exported types
- **Async patterns**: async/await over promises
- **Function style**: Arrow functions for utilities, regular for Svelte methods
- **Optional chaining**: Use `?.` and `??` operators
- **Strict mode**: Enabled

## Svelte (v5)

- **Runes**: Use `$state`, `$derived`, `$effect` for reactivity
- **Component structure**:
  1. Script tag (imports, props, state, functions, effects)
  2. Template (HTML)
  3. Styles (scoped)
- **Keys**: ALWAYS use unique keys in `{#each}` blocks
- **Form semantics**: Use `<fieldset>/<legend>` for grouped inputs
- **Accessibility**: Proper labels, ARIA, semantic HTML

## Naming Conventions

- **Variables/Functions**: camelCase
- **Constants**: UPPER_SNAKE_CASE
- **Classes/Interfaces**: PascalCase
- **Components**: PascalCase (e.g., AnnotationEditor.svelte)
- **Files**: kebab-case for utilities, PascalCase for components
- **Test files**: `*.test.ts` or `ComponentName.test.svelte`

## Comments & Documentation

- **When**: Why, not what (self-documenting code)
- **Format**: JSDoc for public APIs, inline comments for complex logic
- **Non-English text**: Always add English translation comments for Sanskrit/Hindi

## Testing Approach

- **TDD**: Write tests before implementing features
- **Coverage**: Never reduce coverage, maintain 80%+ minimum (95%+ preferred)
- **Mock philosophy**: Mock external APIs but prefer integration tests for internal services
- **Test alongside code**: Add tests in same session as features
- **Svelte components**: E2E tests for critical UI flows

## Data Integrity & Security

- **Data**: Correctness > Maintainability > Performance
- **Input validation**: At system boundaries (user input, external APIs)
- **Output encoding**: Sanitize user-generated content in annotations
- **API security**: Rate limiting, CSRF protection, CORS restrictions
- **Credentials**: Environment variables only, never hardcoded
