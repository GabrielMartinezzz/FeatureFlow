# Plano de testes manuais
Executar em ambiente de demonstração separado. Registar Pass/Fail, resultado observado e captura real para cada linha. Todos os resultados estão por validar.

| ID | Perfil | Ação | Resultado esperado |
|---|---|---|---|
| T01 | Utilizador | Login correto e incorreto | Entrada ou erro |
| T02 | Utilizador | Submeter pedido válido e vazio | Criação pendente ou validação |
| T03 | Utilizador | Consultar pedidos e detalhe | Apenas pedidos próprios e histórico |
| T04 | Product | Aprovar e rejeitar pedidos distintos | Estados atualizados |
| T05 | Product | Priorizar aprovado | Prioridade guardada |
| T06 | Product | Adicionar, reordenar e remover do roadmap | Ordem atualizada; pedido preservado |
| T07 | Project | Definir prazo e responsável | Planeamento guardado |
| T08 | Project | Consultar progresso, prazos e relatórios | Estados, atrasos e contagens corretos |
| T09 | Dev | Iniciar e concluir desenvolvimento | Transições válidas |
| T10 | Dev | Registar atualização e dificuldade | Histórico atualizado |
| T11 | Utilizador | Consultar roadmap | Leitura sem edição |
| T12 | Todos | Terminar sessão e reiniciar servidor | Login exigido; dados persistem |

## Evidências
Guardar capturas reais em docs/evidence/ e saída de testes. Não marcar testes como aprovados antes de os executar.
