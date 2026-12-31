# Assinatura de código e SmartScreen

O instalador do Windows ainda não tem assinatura digital paga, então o SmartScreen pode mostrar o aviso de proteção. Confira o hash SHA-256 publicado na release, clique em **Mais informações** e depois em **Executar assim mesmo**.

## Caminho gratuito: SignPath Foundation

A SignPath Foundation assina gratuitamente projetos open source elegíveis. O certificado sai em nome da fundação, e cada release assinada passa por aprovação manual de um responsável do projeto.

Requisitos principais:

- licença open source aprovada pela OSI, sem dupla licença comercial;
- repositório público, projeto mantido e já lançado na forma que será assinada;
- build automatizado e transparente no GitHub Actions, em máquinas do GitHub;
- autenticação em dois fatores nas contas GitHub e SignPath dos participantes;
- política de assinatura publicada no projeto e na página de download;
- atribuição: Free code signing provided by SignPath.io, certificate by SignPath Foundation.

O workflow `.github/workflows/build-windows.yml` compila e testa no GitHub Actions e tem o passo de assinatura pronto, desligado até existirem a aprovação e os segredos.

## Política de assinatura

- Só são assinados binários compilados a partir do código deste repositório, pelo workflow oficial no GitHub Actions.
- Autores, revisores e aprovadores são definidos pelo mantenedor, Apenas Erik.
- Contribuições de terceiros passam por revisão antes de entrar numa release.
- Hashes SHA-256 de cada arquivo são publicados nas notas da release.
