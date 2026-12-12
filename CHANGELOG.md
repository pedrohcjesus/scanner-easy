# Changelog

Mudanças principais do projeto, mais recente no topo, uma linha por mudança. Datas absolutas (`AAAA-MM-DD`). As entradas anteriores a 2026-11-25 foram reconstruídas a partir do `git log`.

## 2026-12-11

- Um agente só no projeto: `digitalizadora-lead`; os quatro especialistas viraram roteiros em `.claude/playbooks/` que o líder entrega a ajudantes genéricos (decisão do Pedro).

## 2026-11-25

- Organização agêntica do projeto: `AGENTS.md` (com todas as regras do antigo `CLAUDE.md`), `CLAUDE.md` com `@AGENTS.md`, este `CHANGELOG.md`, `.graphifyignore` e o time de agentes em `.claude/agents/`.
- `docs/historico/superpowers/plans/` virou `docs/historico/planos-antigos/` e `docs/historico/superpowers/specs/` virou `docs/historico/especificacoes-antigas/`; os links do índice e dos documentos antigos foram atualizados.
- Realce do PDF (contraste e nitidez de 0 a 100, só em PDF, guardado nos ajustes): trabalho do Pedro commitado a pedido dele no ramo `feat/realce-do-pdf`, depois de `make check` verde (4648 testes). Ainda fora do `main`.
- A pasta do projeto passou de `my-digitalizadora` para `digitalizadora-de-documentos`; `.venv` recriado com `make setup`. Atalhos antigos para `iniciar-digitalizadora.command` precisam ser refeitos.

## 2026-10-18

- Molduras livres (quadriláteros), até 2 fotos por digitalização e modo Rápido não destrutivo com mestre guardado, edição do último arquivo, ampliação e giro.
- Detecção automática de até 2 fotos giradas e do papel por lado; simulador com cenas sintéticas (`DIGITALIZADORA_SIMULATOR_SCENE`).
- Moldura de corte por página no modo Documento (giro e moldura só no manifesto, renderizados ao salvar o PDF).
- Qualidade do JPEG fixa em 100 em toda regravação; arquivos salvos com data, hora e nanossegundos e nunca substituídos.
- Margem de segurança do corte com liga e desliga; botão da pasta renomeado para Salvar, com retorno visual.
- Módulos agrupados em subpacotes por funcionalidade; `tests/architecture/` passa a exigir a regra das camadas, snake_case dos módulos e ausência de ciclos de import.
- Planejamento e pesquisa antigos movidos para `docs/historico/`; README curto, `docs/arquitetura.md`, `docs/desenvolvimento.md` e `CLAUDE.md` para agentes.
- Histórico reescrito para tirar caminhos pessoais e dados de rede.

## 2026-10-17

- Gate 0: a impressora digitaliza por eSCL, pelo USB e pelo Wi-Fi, sem driver da HP.
- MVP em 22 tarefas: servidor FastAPI, página em JS puro, modo Documento de várias páginas com rascunho, manifesto e recuperação, simulador eSCL falso.
- Ajustes de giro, 8 resoluções, corte automático e botão Salvar.

## 2026-10-13

- Levantamento inicial e pesquisa de software de digitalização (registrados em `docs/historico/`); pedido original em `md.md`.
