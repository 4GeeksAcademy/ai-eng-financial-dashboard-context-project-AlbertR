/** ❓ UI-only types for components.md; not part of the API contract. */

/** Lifecycle of one API request as shown by a component: pending, received or failed. */
export type RequestStatus = "loading" | "success" | "error";
