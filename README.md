# NEXUS R6

Aplicativo desktop para organizar perfis de armas do Rainbow Six Siege: valores X e Y, observações e uma biblioteca visual para reconhecer armas em imagens que você importa.

**O que ele não faz:** não lê a memória do jogo, não captura a tela, não controla mouse ou teclado e não aplica X e Y em lugar nenhum. Os valores são anotações suas. Projeto independente, sem vínculo com a Ubisoft.

## Rodar no Windows 10/11

1. Instale o [Python](https://www.python.org/downloads/) 3.10 ou mais novo (64 bits) e marque **Add python.exe to PATH**.
2. Extraia o zip em uma pasta comum, como `Documentos\nexus-r6`.
3. Dê dois cliques em `scripts\instalar.bat` (só na primeira vez; precisa de internet).
4. Dê dois cliques em `scripts\iniciar.bat`.

A interface já vem compilada. Você só precisa do Node.js para alterar o frontend.

### Gerar o .exe

Depois de instalar, rode `scripts\gerar_exe.bat`. O programa sai em `dist\NexusR6\NexusR6.exe`. Para levar a outro PC, copie a pasta `NexusR6` inteira; lá não precisa de Python. O PyInstaller só gera `.exe` rodando no próprio Windows. Como o arquivo não tem assinatura digital, o SmartScreen pode mostrar um aviso.

### Se algo der errado

| Problema | O que fazer |
| --- | --- |
| Nada abre | Veja o arquivo `%LOCALAPPDATA%\NexusR6\nexus.log` |
| Abre no navegador em vez de janela | Instale o [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) (já vem no Windows 11) |
| Erro de DLL no onnxruntime | Instale o [Visual C++ Redistributable x64](https://aka.ms/vs/17/release/vc_redist.x64.exe) |

## Como usar

- **Dashboard:** arma selecionada, valores, últimos perfis e estado dos módulos. No plano X/Y, cada ponto é um perfil.
- **Weapon Library:** clique em uma arma para ver os perfis dela. Sem perfil, aparece o botão para criar.
- **Profile Editor:** salva sozinho. Aceita vírgula ou ponto. No campo, as setas somam 1, Shift soma 10 e Alt soma 0,1. X e Y são independentes: se um estiver inválido, o outro salva mesmo assim.
- **Visual Analyzer:** importe imagens, vincule algumas a armas (referências) e abra as outras para comparar.
- **Settings:** modelo YOLO, limites da análise, demonstração, backup e restauração.

A lista de fábrica tem 114 armas (Y11S4, dezembro de 2026), montada a partir de sites da comunidade. Pode haver erro ou mudança a cada temporada, e tudo é editável. Escudos ficaram de fora.

## Como funciona o reconhecimento

São dois métodos, e os resultados aparecem separados:

| | Comparação (OpenCV) | Detector (YOLO) |
| --- | --- | --- |
| Precisa de | 1 imagem de referência por arma | Modelo treinado por você |
| Reconhece | A mesma arte, mesmo girada, menor ou parcial | Ângulos e cenários variados, se o treino cobrir |
| Mostra | Semelhança: parte dos pontos da referência encontrada | Confiança dada pelo modelo |

- **Semelhança não é probabilidade.** 30% com muitos pontos confirmados pode ser um acerto claro.
- **A comparação não entende 3D.** Outro ângulo ou outra skin da arma costuma falhar.
- **Recorte a arma antes de usar um print como referência.** Menus iguais nos dois prints confundem o resultado.
- **O operador não é detectado.** A imagem mostra a arma; o app lista quem usa essa arma na biblioteca.

### Treinar o YOLO

O aplicativo vem sem modelo, e o detector fica como "pendente" até você instalar um.

1. Junte imagens de cada arma. Como ponto de partida, umas 100 por arma, em mapas, skins e ângulos diferentes. Inclua imagens sem arma nenhuma: sem elas, o modelo tende a ver armas onde não há.
2. Rotule com Label Studio ou CVAT e exporte no formato YOLO. O nome da classe deve ser o nome da arma na biblioteca (`R4-C`, `r4_c` e `R4C` valem).
3. Em um ambiente separado: `pip install -r requirements-train.txt`
4. `python tools/treinar_yolo.py caminho\data.yaml`. Em uma GTX 1050 Ti (4 GB), use `--batch 4` se faltar memória. O PyTorch precisa ser uma versão que ainda aceite essa placa; senão, use o Google Colab.
5. Em Settings, clique em **Instalar modelo** e escolha o `.onnx`.

O Ultralytics usa a licença AGPL-3.0. Confira os termos antes de distribuir um modelo ou programa que dependa dele.

## Onde ficam os dados

Em `%LOCALAPPDATA%\NexusR6`: `nexus.db` (banco), `images`, `models`, `backups` e `nexus.log`. Atualizar ou apagar a pasta do programa não mexe nisso. Para restaurar um backup, feche o app, apague `nexus.db-wal` e `nexus.db-shm` se existirem e coloque o backup no lugar de `nexus.db`.

## Estrutura do código

```
backend/nexus/
  main.py            monta o FastAPI
  db.py              esquema SQLite e lista de fábrica
  schemas.py         validação das entradas
  errors.py          erros e mensagens em português
  repositories/      consultas SQL (armas, perfis, imagens, preferências)
  routers/           endpoints
  services/          matcher (OpenCV), detector (YOLO), analyzer, demo, image_store
backend/tests/       testes de banco, API e analisador
frontend/src/
  pages/             uma página por arquivo
  components/        peças reutilizadas (plano X/Y, filtros, janelas)
  hooks/             dados da API e salvamento automático
  lib/               regras puras, com testes
desktop/launcher.py  sobe o servidor local e abre a janela
tools/               treino do YOLO
```

O caminho de um dado: a página chama `api/client.ts`, que chama um router; o router valida com `schemas.py` e usa um repository, que fala com o SQLite. Depois de cada alteração, a interface recarrega o que está na tela.

## Desenvolvimento

```bat
.venv\Scripts\python -m desktop.launcher --server   :: API em http://127.0.0.1:8756/docs
cd frontend && npm ci && npm run dev                :: interface com recarga automática
npm run build                                       :: recompila a interface usada pelo app
npm test                                            :: testes do frontend
```

`scripts\testar.bat` roda os testes do backend.

### API

| Endpoint | Função |
| --- | --- |
| `GET/POST /api/weapons`, `GET/PUT/DELETE /api/weapons/{id}` | Armas |
| `GET/POST /api/profiles`, `GET/PATCH/DELETE /api/profiles/{id}`, `POST .../duplicate` | Perfis |
| `GET/PUT /api/selection`, `GET /api/dashboard` | Arma selecionada e resumo |
| `GET/PATCH/DELETE /api/settings`, `POST /api/backup` | Preferências e backup |
| `GET/POST /api/images`, `PUT .../reference`, `POST .../crop`, `DELETE` | Imagens |
| `POST /api/analyze` | Classificação de uma imagem |
| `GET/POST/DELETE /api/model` | Modelo YOLO |
| `GET /api/status` | Estado dos módulos |

O servidor só aceita conexões do próprio computador e recusa chamadas vindas de outros sites.
