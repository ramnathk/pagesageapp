# Suggested Commands for PageSage Development

## Testing (IMPORTANT: Use the MCP vitest-runner tool, NOT npm test)

- `mcp__vitest-runner__run-vitest` - Run all tests
- `mcp__vitest-runner__run-vitest-coverage` - Run tests with coverage report
- `npm run test:watch` - Watch mode (for iterative development)

## Development

- `npm run dev` - Start SvelteKit dev server (localhost:5173)
- `npm run build` - Build for production
- `npm run preview` - Preview production build

## Validation & Quality

- `npm run check` - TypeScript & Svelte checks
- `npm run lint` - ESLint + Prettier
- `npm run format` - Auto-format code
- `npm run validate` - Run lint + check + test + build (before commit)

## Setup & Verification

- `npm run verify-setup` - Verify environment setup (UC-1)
- `npm run test:gemini` - Test Gemini API integration

## Documentation Lookup (Priority Order)

1. **context7** - Official library docs (React, Svelte, TypeScript, npm packages)
2. **exa** - Community content, real-world examples
3. **mcp**exa**web_search_exa** - General web search (NOT built-in WebSearch)

## Git Workflow

- **Branch strategy**: main only (short-lived feature branches)
- **Commit format**: `<type>: <description>` (conventional commits)
- **Merge strategy**: Squash and merge (clean history)
- **Pre-commit**: Must pass `npm run validate`

## Key Files to Know

- `.env.local` - Credentials (git-ignored)
- `package.json` - Scripts and dependencies
- `src/lib/` - Shared components, services, types
- `src/routes/` - SvelteKit pages and API routes
- `docs/` - Architecture docs and specifications
