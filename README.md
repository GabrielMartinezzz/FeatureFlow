# FeatureFlow — versão funcional baseada nos wireframes Figma

A interface utiliza a estrutura visual e o CSS do projeto Figma Make fornecido. A lógica deixou de depender dos arrays estáticos do protótipo: usa API Flask e SQLite.

## Requisitos
- Node.js 22.12+ (recomendado Node 22 LTS)
- Python 3.10+

## Instalação (macOS/Linux)
```bash
cd FeatureFlow_Figma_Funcional
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
corepack enable
pnpm install --frozen-lockfile
pnpm run build
python server.py
```
Abrir **http://127.0.0.1:5000**. O servidor serve a versão compilada do React e a API na mesma origem.

## Contas de demonstração
| Perfil | Email |
| --- | --- |
| Utilizador | tiago@roadmap.pt |
| Product Manager | ricardo@roadmap.pt |
| Gestora de Projeto | ana@roadmap.pt |
| Desenvolvimento | sofia@roadmap.pt |

Palavra-passe para todas: `Demo12345!`

## Funcionalidades
- US1–3: submissão, validação, listagem privada e histórico cronológico.
- US4–6: avaliação, prioridade, roadmap, reordenação e remoção sem eliminar pedidos.
- US7–9: progresso, prazos, atrasos, relatórios com contagens reais.
- US10–12: consulta de funcionalidades, dificuldades, estados e atualizações de desenvolvimento.
- US13: roadmap em modo de leitura para utilizadores.
- Autorização aplicada no servidor, e dados persistentes em SQLite.

## Notas
- Base de dados criada automaticamente na primeira execução; inclui dados de exemplo.
- O protótipo Figma tinha conteúdo estático. A presente versão preserva o aspeto geral e implementa interações reais, podendo diferir pontualmente dos ecrãs originais.
- A atribuição de equipas e datas foi disponibilizada a Product Manager/Gestora de Projeto por não existir uma User Story específica a definir quem efetua estas operações.
- Aplicação de demonstração académica, não preparada para produção (endurecimento de segurança, HTTPS, proteção CSRF, testes de integração e implantação necessários).

## Testes automatizados
Com o ambiente Python ativo: `python -m unittest discover -s tests -v`.
Os testes usam bases SQLite temporárias, sem alterar os dados da aplicação.
