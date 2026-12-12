# Four coding exercises

[April 2026 archive](../README.md) · [Tools used](tool-ecosystem-comparison.md)

These briefs reconstruct the original manual exercises. No fixed grader, matched seeds or repeated trials were recorded. Line counts describe the generated files and carry no quality score.

## 1. Single-file Pygame exercise

> Build an original space game in one Python file. Draw the objects with Pygame primitives. Include movement, screen wrapping, collision detection, a score and a restart action. Use no external assets or documentation retrieval.

The first Qwen3.5 version ran to 519 lines. Larger objects wrapped awkwardly, and expired projectiles remained in the simulation. The first Gemma 4 31B IT attempt needed no reported fixes in the same manual check. Useful regression checks include crossing each edge with the largest object, running several rounds and confirming that expired objects disappear.

## 2. Market dashboard

> Use current [CoinGecko documentation](https://docs.coingecko.com/) to build a responsive dashboard for BTC, ETH, SOL and XRP. Include seven-day sparklines, clear loading states, and a way to retry after an error.

The run used Context7 and produced a 629-line dashboard. Check small screens, a missing data series, a rate-limited response and recovery after refresh. A rendered chart alone cannot verify the timestamps or units.

## 3. Persistent task board

> Build a board with editable cards, drag-and-drop between columns and persistence across refreshes. Use browser tooling to verify the interactions.

The 1,717-line result used Context7 and Chrome DevTools MCP. Three failure modes stood out. Calling `preventDefault()` during `dragstart` cancelled the drag. Parsed JSON restored data without class methods. Clicks on a nested icon bypassed a handler that checked only the immediate target.

The fixes retained the native drag, reconstructed objects on load and used `closest()` to find the intended control. The final manual check moved a card, refreshed the page and confirmed that the card remained in its new column.

## 4. Protected dashboard

> Build a Next.js application in TypeScript with Tailwind styling. Support registration, login and logout, a protected dashboard and input validation. Use SQLite through better-sqlite3 and manage JWT sessions with jose. Include middleware and smoke tests.

The exercise checks the signed-out redirect, invalid input, successful login, dashboard access and logout. The notes do not record a complete pass count or a security review.
