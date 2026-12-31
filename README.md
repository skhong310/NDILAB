# NDI Lab 웹사이트

공개 주소: https://skhong310.github.io/NDILAB/

`content/` 폴더의 파일을 고쳐 저장(Commit)하면 사이트가 자동으로 다시 만들어져 공개됩니다. 보통 몇 분 안에 반영됩니다.

## 웹에서 고치는 방법
1. [content 폴더](https://github.com/skhong310/NDILAB/tree/main/content)에서 고칠 파일을 엽니다.
2. 오른쪽 위 연필 아이콘을 누르고 내용을 고칩니다.
3. **Commit changes**를 누르고 main에 바로 저장합니다.
4. [Actions](https://github.com/skhong310/NDILAB/actions)에서 초록색 체크가 뜨면 반영된 것입니다. 빨간색 X가 뜨면 형식 오류이며, 공개된 사이트는 이전 상태로 유지됩니다.

새 파일이나 사진은 해당 폴더에서 **Add file**로 올립니다. 이 저장소는 공개이므로 올린 파일과 수정 이력은 누구나 볼 수 있습니다.

## 자주 하는 일
- 논문 추가: `content/papers.txt`에서 해당 연도(`## 2026`) 바로 아래에 한 줄 추가. 번호·통계는 자동.
  형식: `저자, "제목", 학술지, 권(호), 페이지, 연월.`  게재승인은 끝에 `(Accept)`, 투고 중은 `(Submitted)`.
  홈 화면 "최근 SCI(E) 논문"에는 `content/sci-journals.txt`에 적힌 SCIE 학술지의 게재 논문이 최신순으로 6편 자동 표시됩니다. 게재승인·투고 중·Early Access 논문은 빠지며, 권(호)와 연월을 적으면 나타납니다. 처음 게재한 SCIE 학술지는 그 목록에 한 줄 추가하세요.
- 학회 발표: `content/conferences.txt` (같은 형식, 초청은 맨 앞 `(Invited)`).
- 뉴스/행사: `content/posts/`에 파일 하나 = 게시글 하나. 위쪽에 `title:`, `date: 2026.10.23`, `board: news` 또는 `events`, `tag: 수상/발표/모집/소식`, 그 아래 `---` 다음 줄부터 본문(HTML). 사진은 `assets/img/posts/`에 넣고 `<img src="assets/img/posts/파일.jpg">`. 목록·상세 페이지·이전/다음 링크는 자동.
- 구성원: `content/people.json` (졸업 시 groups → alumni 로 옮기기).
- 특허·수상·강의: `patents.txt`, `awards.txt`, `teaching.txt`.
- 연구 소개: `content/research/*.txt` (위쪽 메타 + `---` 아래 본문).

## 사진
사진·연구 그림은 assets/img/ 에 들어 있습니다 (학교 CMS에서 내려받아 크기를 줄인 사본). people.json의 photo에 CMS 주소가 있어도, 같은 이름의 파일이 assets/img/에 있으면 그 파일을 씁니다. 새 사진은 assets/img/에 넣고 photo에 "assets/img/파일명"을 적으세요.

## 내 컴퓨터에서 확인하기
Python 3.12 이상에서 `python3 build.py`를 실행하면 `docs/`에 사이트가 만들어집니다 (외부 라이브러리 불필요). `docs/`는 저장소에 올리지 않습니다.
`PREVIEW=1 python3 build.py`는 claude.ai 미리보기용으로 `preview/`에 만듭니다.
