# data/

용량이 큰 파일은 레포에 포함되지 않는다 (GitHub 파일당 한도 100MB).
아래 파일들은 각자 받아서 이 폴더에 둔다.

| 파일 | 크기 | 출처 |
|---|---:|---|
| `nebius_openhands.parquet` | 1.94 GB | HuggingFace `nebius/SWE-rebench-openhands-trajectories` |

`.pkl` 과 나머지 `.parquet` 은 위 원본에서 생성한 중간 산출물이라 `src/` 의
스크립트를 돌리면 다시 만들어진다.

같은 폴더의 `.txt` / `.json` 은 분석 결과 기록이라 레포에 포함되어 있다.
`CLAUDE.md` 가 근거로 인용하는 파일들이다.
