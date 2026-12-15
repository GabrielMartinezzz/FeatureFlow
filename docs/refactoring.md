# Refactoring
- Extract Module: tipos, API e formatação de datas separados de App.tsx.
- Extract Component: Badge e Panel movidos para components.tsx sem mudar JSX.
- Extract Function: request_items centraliza a leitura de listas SQLite.
- Replace Magic Literal with Constant: estados de relatórios e prioridades.
- Remoção da constante ROLES não utilizada.

Validação: executar a mesma suite nas duas versões e comparar resultados; repetir os testes manuais. Não foi possível executar Flask ou instalar dependências neste ambiente. A compilação sintática Python foi verificada. O build frontend e a execução CI estão pendentes.
