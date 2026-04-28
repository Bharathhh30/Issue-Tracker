# Frontend Copilot Instructions

These rules apply to all frontend code in `frontend/src/`. Treat every rule as non-negotiable
unless explicitly overridden in a screen-specific ticket.

---

## Stack

React 18 · TypeScript · Vite · Tailwind CSS · shadcn/ui · Aceternity UI · Framer Motion ·
TanStack Query · React Router v6 · React Hook Form · Zod · Lucide React

---

## 1. Component Rules

- **Arrow functions only** — `const MyComponent = () => {}`. Never function declarations for components.
- **One component per file** — filename matches component name exactly.
- **PascalCase filenames** — `IssueStatusBadge.tsx`, never `issueStatusBadge.tsx`.
- **Props interface named `ComponentNameProps`** — always a separate named interface, never inline.

```tsx
// ✅ Correct
interface IssueCardProps {
  issue: Issue;
  onClick: (id: string) => void;
}

const IssueCard = ({ issue, onClick }: IssueCardProps) => {
  return (...)
}

export default IssueCard;

// ❌ Wrong — function declaration
function IssueCard({ issue }: { issue: Issue }) {}

// ❌ Wrong — inline type
const IssueCard = ({ issue }: { issue: Issue }) => {}
```

- **Default exports for pages and components**, named exports for utilities, hooks, types, constants.
- **Never use `React.FC`** — type the props interface directly.
- **No `any`** — use `unknown` + type narrowing if the type is truly unknown.

---

## 2. File Structure & Import Aliases

Path aliases are configured in `vite.config.ts`. Always use aliases — never relative paths with `../`.

```ts
// ✅ Correct
import { IssueCard } from "@/components/issues/IssueCard";
import { useIssues } from "@/hooks/useIssues";
import { queryKeys } from "@/lib/queryKeys";
import type { Issue } from "@/types";

// ❌ Wrong — relative path
import { IssueCard } from "../../../components/issues/IssueCard";
```

**Folder responsibilities:**

| Folder | What goes here |
|---|---|
| `components/ui/` | shadcn generated components — **never edit manually** |
| `components/motion/` | `PageWrapper`, `StaggerList`, `StaggerItem`, `AnimatedNumber` |
| `components/layout/` | `Sidebar`, `Topbar`, `AppLayout`, `MobileNav` |
| `components/common/` | `EmptyState`, `ConfirmDialog`, `StatusBadge`, `PriorityBadge` |
| `components/issues/` | `IssueTable`, `IssueCard`, `IssueForm`, `IssueDetailMeta` |
| `components/projects/` | `ProjectCard`, `ProjectForm`, `ProjectColorPicker` |
| `components/auth/` | `LoginCard`, `AuthLayout`, `OAuthButton` |
| `pages/` | Route-level page components only — no logic, just composition |
| `hooks/` | Custom hooks — always prefixed with `use`, camelCase filename |
| `lib/` | `motion.ts`, `queryKeys.ts`, `api.ts`, `utils.ts`, `constants.ts` |
| `services/` | API fetcher functions called by hooks |
| `store/` | Theme state only (light/dark/system via localStorage) |
| `types/` | TypeScript interfaces — `Issue`, `Project`, `User`, `Comment` |
| `router/` | React Router setup, route definitions, auth guards |
| `config/` | Environment config, API base URL, app-level constants |

---

## 3. State Management

**TanStack Query is the only state manager.** There is no Zustand, no Redux.

- **All server state** (issues, projects, users, comments) → TanStack Query
- **Theme** (light/dark/system) → `localStorage` + React Context in `store/`
- **Transient UI state** (modal open, dropdown open) → `useState` local to the component
- **Never `useEffect` to fetch data** — use `useQuery` always

---

## 4. TanStack Query

All query keys live in `lib/queryKeys.ts`. Never inline query key strings.

```ts
// lib/queryKeys.ts
export const queryKeys = {
  issues: {
    all:    ['issues'] as const,
    list:   (projectId: string, filters?: IssueFilters) =>
              ['issues', 'list', projectId, filters] as const,
    detail: (id: string) => ['issues', 'detail', id] as const,
  },
  projects: {
    all:    ['projects'] as const,
    detail: (id: string) => ['projects', 'detail', id] as const,
  },
  users: {
    me: ['users', 'me'] as const,
  },
}
```

**Query conventions:**
```ts
// ✅ Correct — wrapped in a custom hook
const useIssues = (projectId: string, filters?: IssueFilters) => {
  return useQuery({
    queryKey: queryKeys.issues.list(projectId, filters),
    queryFn:  () => api.issues.list(projectId, filters),
    staleTime: 60_000,
    gcTime:    300_000,
  });
};

// ❌ Wrong — useQuery called directly in a component
const MyPage = () => {
  const { data } = useQuery({ queryKey: ['issues'], queryFn: fetchIssues })
}
```

**Mutation conventions — always implement optimistic updates:**
```ts
const useCreateIssue = (projectId: string) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: api.issues.create,
    onMutate: async (newIssue) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.issues.all });
      const prev = queryClient.getQueryData(queryKeys.issues.list(projectId));
      queryClient.setQueryData(queryKeys.issues.list(projectId), (old: Issue[]) => [
        ...old,
        newIssue,
      ]);
      return { prev };
    },
    onError: (_, __, ctx) => {
      queryClient.setQueryData(queryKeys.issues.list(projectId), ctx?.prev);
      toast.error("Failed to create issue. Your changes have been restored.");
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.issues.all });
      toast.success("Issue created.");
    },
  });
};
```

- `isError` must always render an `ErrorState` component — never silently fail or render nothing.
- Wrap `useQuery` in custom hooks per entity — one hook per API resource.

---

## 5. Forms — React Hook Form + Zod

Every form uses React Hook Form with a Zod schema. No exceptions.

```tsx
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

const createIssueSchema = z.object({
  title: z.string().min(1, "Title is required").max(500),
  description: z.string().optional(),
  priority: z.enum(["CRITICAL", "HIGH", "MEDIUM", "LOW"]),
});

type CreateIssueFormValues = z.infer<typeof createIssueSchema>;

const IssueForm = () => {
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<CreateIssueFormValues>({
    resolver: zodResolver(createIssueSchema),
  });

  const onSubmit = async (values: CreateIssueFormValues) => { ... };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <div className="space-y-2">
        <Label htmlFor="title" className="text-xs font-medium text-zinc-600 tracking-wide uppercase">
          Title <span className="text-red-500 ml-0.5">*</span>
        </Label>
        <Input
          id="title"
          {...register("title")}
          aria-describedby="title-error"
          className="h-10 bg-zinc-50 border-zinc-200 focus-visible:ring-amber-500 focus-visible:border-amber-500"
        />
        {errors.title && (
          <p id="title-error" className="text-xs text-red-500">{errors.title.message}</p>
        )}
      </div>
    </form>
  );
};
```

- Define Zod schemas in the same file as the form component.
- Type form values with `z.infer<typeof schema>` — never write types manually for form values.
- Field errors always appear inline under the field — never in a toast.

---

## 6. Routing — React Router v6

```tsx
// router/index.tsx
import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { AuthGuard } from "@/router/AuthGuard";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AuthGuard><AppLayout /></AuthGuard>,
    children: [
      { index: true, element: <Dashboard /> },
      { path: "projects", element: <Projects /> },
      { path: "projects/:projectId", element: <ProjectDetail /> },
      { path: "issues", element: <Issues /> },
      { path: "issues/:issueId", element: <IssueDetail /> },
    ],
  },
  { path: "/login", element: <Login /> },
  { path: "*", element: <NotFound /> },
]);
```

- All route definitions live in `router/index.tsx` — never spread across pages.
- `AuthGuard` component in `router/AuthGuard.tsx` handles redirect to `/login` when unauthenticated.
- Use `useNavigate` and `useParams` from `react-router-dom` — never `window.location`.

---

## 7. Motion & Animation

All animation presets live in `lib/motion.ts`. **Never inline durations or easing values.**

```tsx
// ✅ Correct
import { fadeUp, scaleIn, staggerContainer, staggerItem } from "@/lib/motion";

<motion.div {...fadeUp}>...</motion.div>

// ❌ Wrong — inline animation values
<motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
```

- Every page must be wrapped in `<PageWrapper>` from `@/components/motion/PageWrapper`.
- Every list must use `<StaggerList>` + `<StaggerItem>` on initial load.
- Every dialog/modal must use `scaleIn` preset via Framer `AnimatePresence`.
- Always add `useReducedMotion()` guard — render static fallback if `true`.

---

## 8. Styling Rules

- **Tailwind only** — no CSS files, no CSS modules, no styled-components, no inline `style={{}}`.
- **No hardcoded hex colors** — Tailwind tokens only (`text-zinc-900`, `bg-amber-600`).
- **Always write dark mode pairs** — `bg-white dark:bg-zinc-900`.
- **No arbitrary values** unless absolutely unavoidable — never `p-[13px]`.
- Use `cn()` from `@/lib/utils` for conditional classNames — never string concatenation.

```tsx
// ✅ Correct
import { cn } from "@/lib/utils";
<div className={cn("base-classes", isActive && "active-classes", className)} />

// ❌ Wrong
<div className={"base-classes " + (isActive ? "active-classes" : "")} />
```

---

## 9. TypeScript Rules

- `strict: true` in `tsconfig.json` — never disable strict mode.
- No `any` — use `unknown` with type guards if needed.
- All API response shapes defined as interfaces in `types/`.
- Prefer `interface` over `type` for object shapes; use `type` for unions and aliases.
- Always type function return values explicitly on hooks and service functions.

---

## 10. API Layer

API calls live in `services/` and are called only from hooks in `hooks/`. Never call `api` directly from components.

```ts
// services/issues.ts
import { apiClient } from "@/lib/api";
import type { Issue, CreateIssuePayload } from "@/types";

export const issuesService = {
  list:   (projectId: string, filters?: IssueFilters) =>
            apiClient.get<Issue[]>(`/projects/${projectId}/issues`, { params: filters }),
  detail: (id: string) =>
            apiClient.get<Issue>(`/issues/${id}`),
  create: (payload: CreateIssuePayload) =>
            apiClient.post<Issue>("/issues", payload),
  update: (id: string, payload: Partial<CreateIssuePayload>) =>
            apiClient.put<Issue>(`/issues/${id}`, payload),
  delete: (id: string) =>
            apiClient.delete(`/issues/${id}`),
};
```

- `lib/api.ts` exports the axios instance with base URL from env + auth token interceptor.
- Never expose raw axios in components — always go through `services/` → `hooks/`.

---

## 11. Accessibility

- All interactive elements must be keyboard-navigable — logical Tab order required.
- Focus ring: `focus-visible:ring-2 ring-amber-500 ring-offset-2` — **never remove `outline`**.
- Icon-only buttons: `aria-label` required without exception.
- Form fields: `htmlFor` + `id` always paired, errors linked via `aria-describedby`.
- Color is never the sole state indicator — always pair with icon or text label.
- Semantic HTML — use `<nav>`, `<main>`, `<aside>`, `<header>` — never div-everything.

---

## 12. Definition of Done

Every screen before marking complete:

- [ ] Light mode correct
- [ ] Dark mode correct
- [ ] Empty state implemented
- [ ] Skeleton matches real content shape
- [ ] Error state handled (`isError`)
- [ ] Async buttons show loading spinner
- [ ] Page entry uses `<PageWrapper>`
- [ ] Lists use `<StaggerList>` + `<StaggerItem>`
- [ ] Dialogs use `scaleIn` animation
- [ ] `prefers-reduced-motion` respected
- [ ] Keyboard navigable
- [ ] Icon-only buttons have `aria-label`
- [ ] No hardcoded hex colors
- [ ] No inline animation durations
- [ ] Tested at 375px mobile viewport
