# Detect Review Target

Used by every `review-workflow-*` skill to locate the target language and the files in scope before any rules are applied.

## Step 1: Detect language and framework

Probe the project root (or the user-specified scope folder) for the markers below. Run these probes in parallel where possible.

| Marker file / pattern                              | Language target |
| -------------------------------------------------- | --------------- |
| `*.csproj` containing `Sdk="Microsoft.NET.Sdk.Web"` and `PackageReference Include="Dapr.Workflow"` | `dotnet`        |
| `*.csproj` referencing `CommunityToolkit.Aspire.Hosting.Dapr` or an `*.AppHost` project | `aspire` (treat as `dotnet` plus Aspire-specific notes) |
| `pyproject.toml` with `dapr[workflow]` (1.19 and later), `dapr-ext-workflow` (pre-1.19), or plain `dapr` in a scope whose `.py` files import `dapr.ext.workflow` | `python`        |
| `pom.xml` that depends on `io.dapr.spring` (the `dapr-spring-boot-starter` or the `dapr-spring-bom`) or on `io.dapr:dapr-sdk-workflows`, in a scope with `.java` files, and that uses Spring Boot: the `io.dapr.spring` starter or BOM, a `spring-boot-starter-parent` parent, or an `org.springframework.boot` dependency (the `spring-boot-maven-plugin` alone does not count) | `java`          |
| `package.json` that lists `@dapr/dapr` in its own `dependencies` (not `devDependencies`), with `.ts` files whose nearest `package.json` is that one | `typescript`    |

If multiple targets exist (e.g., a `.NET` Aspire solution with a sibling Python app), confirm the scope with the user before continuing.

Two Java builds are not supported:

- a `build.gradle` or `build.gradle.kts` that references `io.dapr` (Gradle);
- a `pom.xml` that depends on `io.dapr:dapr-sdk-workflows` without Spring Boot (plain Java).

If the only Java Dapr build in scope is one of these and no other marker above is present, stop the review without applying any rule and emit the "Nothing to review" report from [`review-report-format.md`](review-report-format.md) exactly as that template shows (the skill's heading, `Target:` the scope root, `Found: 0 critical, 0 warnings, 0 suggestions, 0 to verify`), with these fixed parts:

- `Language: java`
- `Nothing to review: ` followed by the stop sentence below and a full stop
- `## Next steps` with exactly one bullet: `- The Java review checklists cover Maven projects that use Spring Boot and the Dapr Spring Boot starter; create-workflow-java and create-pubsub-java show that layout.`

The stop sentence is, for Gradle: "Gradle projects are not supported by the Java review checklists; the checklists assume Maven and Spring Boot", and for plain Java: "Plain Java projects without Spring Boot are not supported by the Java review checklists; the checklists assume Maven and Spring Boot". If a marker above is also present (a Maven Spring Boot module or another language), treat the unsupported module as out of scope (leave its folder out of every file list), add its folder to `skipped` with the same stop sentence as the reason, name it in one `Next steps` bullet of the report (and in the scope prompt when one is asked), and continue with the supported target.

Three TypeScript cases are decided here so every review reaches the same answer:

- Only a `dependencies` entry counts. `@dapr/dapr` under `devDependencies`, or present only because another package depends on it (`node_modules`, a lockfile), does not mark a Dapr app; the `package.json` is not a match.
- A `tsconfig.json` is not required, but `.ts` files are. A `package.json` that lists `@dapr/dapr` with no `.ts` file whose nearest `package.json` is that one (ignoring `node_modules/`, `dist/` and `*.d.ts`) and only `.js` files is a JavaScript project, which is not supported. If no other marker above is present, stop the review without applying any rule and emit the "Nothing to review" report from [`review-report-format.md`](review-report-format.md) exactly as that template shows (the skill's heading, `Target:` the scope root, `Found: 0 critical, 0 warnings, 0 suggestions, 0 to verify`), with these fixed parts:
  - `Language: typescript`
  - `Nothing to review: JavaScript projects without TypeScript sources are not supported by the TypeScript review checklists; the checklists assume .ts files and the @dapr/dapr SDK.`
  - `## Next steps` with exactly one bullet: `- The TypeScript review checklists cover .ts projects that list @dapr/dapr in dependencies; create-workflow-typescript shows that layout.`

  If a marker above is also present, add the folder to `skipped` with the same sentence as the reason, leave it out of every file list, and continue with the supported target. A project with both `.js` and `.ts` files is `typescript`; only the `.ts` files are listed.
- Several `package.json` files (a monorepo) are judged one file at a time: a `.ts` file belongs to the nearest `package.json` above it, and only counts when that file passes the marker above. A workspace root that lists `@dapr/dapr` does not pull in a package folder whose own `package.json` does not. The folder of a package whose own `package.json` does not match goes into `skipped` with the reason "nearest package.json does not list @dapr/dapr in dependencies". A `.ts` file with no `package.json` above it (within the scope root or higher) is out of scope: it is left out of every file list and not added to `skipped`, because no package can list the SDK for it. Several matching packages in one scope are one `typescript` review.

If no marker is found, stop the review and tell the user the target is not a recognized Dapr Workflow project.

## Step 2: Locate workflow, activity, and management code

Build three file lists. Globbing must be limited to the scope folder agreed in `review-scope-prompt.md`.

### .NET / Aspire targets

- **Workflow files** — files containing a class that derives from `Workflow<` (use `Grep` for `: Workflow<` or `: Workflow ` in `**/*.cs`). The conventional folder is `Workflows/`, but do not require it.
- **Activity files** — files containing a class that derives from `WorkflowActivity<` (use `Grep` for `: WorkflowActivity<` in `**/*.cs`). Conventional folder: `Activities/`.
- **Management endpoints** — files registering minimal-API routes that talk to `DaprWorkflowClient` (use `Grep` for `DaprWorkflowClient` and `Map(Get|Post|Put|Delete)` in `**/*.cs`, typically `Program.cs`).

### Python targets

- **Workflow files** — files containing `@wfr.workflow` or `@workflow_runtime.workflow` decorators (use `Grep` for `@.*\.workflow\(` in `**/*.py`). Conventional file: `workflow.py`.
- **Activity files** — files containing `@wfr.activity` or equivalent decorators (use `Grep` for `@.*\.activity\(` in `**/*.py`). Conventional file: `activities.py`.
- **Management endpoints** — files declaring HTTP routes that call `DaprWorkflowClient` methods (use `Grep` for `DaprWorkflowClient`, `schedule_new_workflow`, `get_workflow_state`, `terminate_workflow`, `pause_workflow`, `resume_workflow`, `raise_workflow_event` in `**/*.py`). Conventional file: `main.py`.

### Java targets

- **Workflow files** — files containing a class that implements `io.dapr.workflows.Workflow` (use `Grep` for `implements .*\bWorkflow\b` in `**/*.java`, and drop matches that only implement `WorkflowActivity`). There is no conventional folder; the create skill puts every class in the application package.
- **Activity files** — files containing a class that implements `io.dapr.workflows.WorkflowActivity` (use `Grep` for `implements .*\bWorkflowActivity\b` in `**/*.java`). A nested activity class counts: the file that declares it is an activity file.
- **Management endpoints** — files that use `DaprWorkflowClient` together with Spring MVC mappings (use `Grep` for `DaprWorkflowClient` and `@(Get|Post|Put|Delete|Request)Mapping` in `**/*.java`, and keep the files that match both), typically one `@RestController`. Controllers often delegate to a service bean instead (the controller → `WorkflowService` split): when a `@RestController` with Spring MVC mappings calls a method of an injected bean whose class uses `DaprWorkflowClient`, add both files to `management_files` and treat the pair as one management surface. Follow the call one level only (controller → bean).

Ignore everything under `target/` (Maven build output) and under `src/test/` (tests and their mocks).

**Java properties.** Read a Spring property from the app module's `src/main/resources/`: `application.properties`, `application.yml` and `application.yaml`, plus the profile files `application-<profile>.properties`, `application-<profile>.yml` and `application-<profile>.yaml` for each active profile. The active profiles come from `SPRING_PROFILES_ACTIVE` in the app's `env` in `dapr.yaml`, else from `spring.profiles.active` in the base files. Precedence follows Spring: a profile file wins over the base files, a later active profile wins over an earlier one, and in the same folder a `.properties` file wins over a `.yml` / `.yaml` file. `${key:default}` falls back to `default` when no file sets the key. Use it when a rule needs a property value, for example a `@Value("${…}")` argument.

### TypeScript targets

- **Workflow files** — files containing a workflow function: a function annotated `TWorkflow`, or whose first parameter is a `WorkflowContext` (use `Grep` for `TWorkflow|WorkflowContext` in `**/*.ts`). Either signal alone is enough, because either alone identifies a workflow function: a workflow that is a generator in neither form is found through its `TWorkflow` annotation, and one that carries no annotation is found through its context parameter. Conventional file: `workflow.ts`.
- **Activity files** — files containing an activity function: a function whose first parameter is a `WorkflowActivityContext` (use `Grep` for `WorkflowActivityContext` in `**/*.ts`). Conventional file: `activities.ts`.
- **Management endpoints** — files that use `DaprWorkflowClient` together with Express routes (use `Grep` for `DaprWorkflowClient` and ``\.(get|post|put|patch|delete)\(\s*["'`/]`` in `**/*.ts`, and keep the files that match both), typically `src/index.ts`.

Ignore everything under `node_modules/`, under `dist/` (the `outDir` of the generated `tsconfig.json`) and every `*.d.ts` file.

## Step 3: Record the target

Pass the following structured result back to the calling skill:

```
language: dotnet | aspire | python | java | typescript
workflow_files: [ ... ]
activity_files: [ ... ]
management_files: [ ... ]
skipped: [ ... ]
scope_root: <absolute path>
```

Empty lists are valid. When the list the calling skill reviews is empty, the skill emits the "Nothing to review" report defined in [`review-report-format.md`](review-report-format.md) and stops; an empty list is not itself a rule finding.
