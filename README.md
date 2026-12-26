# Deep Dive into Authentication

Code and interactive components for the book. The prose lives in Notion.

| Path | Contents |
| --- | --- |
| `chapters/` | One self-contained concept demo per chapter |
| `components/` | Static simulations embedded in the Notion pages |

## Chapters

| Chapter | Demo | Component |
| --- | --- | --- |
| 5. OAuth 2.0 & PKCE | [chapters/05-oauth2](chapters/05-oauth2/README.md) | [pkce-flow](https://brian-huanggg.github.io/Deep-dive-into-authentication/pkce-flow/) |

The cumulative application that the mini projects build will live in `app/` once it starts.

## Components

| Component | Local file | GitHub Pages |
| --- | --- | --- |
| Salt Simulator | [index.html](components/salt-simulator/index.html) | [salt-simulator](https://brian-huanggg.github.io/Deep-dive-into-authentication/salt-simulator/) |
| Salt Attack Cost Simulator | [index.html](components/salt-attack-cost/index.html) | [salt-attack-cost](https://brian-huanggg.github.io/Deep-dive-into-authentication/salt-attack-cost/) |
| Argon2id Memory Simulator | [index.html](components/argon2id-memory/index.html) | [argon2id-memory](https://brian-huanggg.github.io/Deep-dive-into-authentication/argon2id-memory/) |
| bcrypt Cost Factor Chart | [index.html](components/bcrypt-cost/index.html) | [bcrypt-cost](https://brian-huanggg.github.io/Deep-dive-into-authentication/bcrypt-cost/) |
| OAuth 2.0 vs. OpenID Connect | [index.html](components/oidc-flow/index.html) | [oidc-flow](https://brian-huanggg.github.io/Deep-dive-into-authentication/oidc-flow/) |
| ID Token Validation Lab | [index.html](components/oidc-validation/index.html) | [oidc-validation](https://brian-huanggg.github.io/Deep-dive-into-authentication/oidc-validation/) |

Each component is a folder in `components/` with its own `index.html`, served at
`https://brian-huanggg.github.io/Deep-dive-into-authentication/<folder>/`.

- Name the folder after the topic, not the chapter number. The name is part of the URL, so
  renaming it breaks the Notion embed.
- Simulate with generated data. No real sign-in, tokens or secrets: the site is public.
- There is no build step. Preview locally, then open <http://localhost:5500/pkce-flow/>:

```bash
python3 -m http.server 5500 --directory components
```

Pushing changes under `components/` to `main` deploys them with
[GitHub Actions](.github/workflows/deploy-components.yml). This needs **Settings → Pages → Source** set to
**GitHub Actions** once. To embed a component, paste its URL into a Notion `/embed` block.
