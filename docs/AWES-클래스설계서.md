# 클래스 설계서 — 초안 (10/09 결정 반영)

> 7주차 산출물(10/17 마감) 초안. 양식은 CBD 가이드 2.1절(`templates/_CBD_가이드_추출.txt`).
> 근거는 유스케이스 명세서 완성본 14건(기본·대안 시나리오), 요구사항정의서(IM-001),
> 프로젝트 계획서 2.3.5 주요 컴포넌트, WBS 산출물 칸의 클래스 이름이다(당시 로컬 v2.2 — 제출한 WBS 1.0(`드라이브_업로드/제출본/AWES-WBS-1.0.xlsx`)과 산출물 칸이 같다).
> 제출본 docx 는 `python docs/AWES-클래스설계서_변환.py` 로 만든다 — 이 md 가 원본이다.
> 표 칸 안의 `|` 는 `\|` 로 적는다. `※` 로 시작하는 줄은 docx 에 비고로 나가고, `>` 줄은 md 에만 남는다.

## 0. 결정 사항 (10/09)

> 10/09 결정 — 아래 1~9 모두 확정. 정할 것(3·7·8)은 제안대로, 나머지는 초안대로 확인했다. 바꾸려면 이유 칸의 근거가 왜 더는 맞지 않는지를 같이 적는다.

| # | 항목 | 결정 | 이유 |
|---|---|---|---|
| 1 | 클래스 ID 체계 | `SS_DC_<서브시스템>-<번호>` · 공통은 `000` (양식 예시 체계) | 15주차 추적서가 요구사항→유스케이스→클래스로 잇는다. 서브시스템 코드가 있으면 유스케이스 ID와 바로 맞물린다. `SS` 는 가이드 예시의 프로젝트 ID 자리로, 유스케이스 명세서부터 써 온 값이다 |
| 2 | 클래스도 단위 | **유스케이스별 14장**(양식 그대로). 속성·오퍼레이션은 클래스마다 한 장에서만 펼치고 다른 장은 이름만 | 같은 클래스를 매 장 펼치면 반복되고, 0.1 의 "서브시스템별 3장 + 공통 1장" 은 한 장에 12~17개라 글자가 4~6pt 로 줄어 못 읽었다 |
| 3 | 시퀀스도 단위 | **유스케이스별 14장**(양식 그대로) — 조회 030-02·03 도 나눈다 | 각각 메시지가 4~5개라 나누는 품이 거의 없다. 합치면 시퀀스도 ID 칸에 ID 가 두 개 들어가고 양식과 달라진다 |
| 4 | 사상·특징 정의 | **공통 클래스 하나**(`IntentMapper`·`FeatureExtractor`) | 오프라인(010-03)과 온라인(020-01)이 같은 정의를 써야 한다(`QUR.EVL.001`). 두 벌로 두면 반드시 어긋난다 |
| 5 | 연동 클래스 | `HarnessAdapter` 인터페이스로 잠정 정의 | OpenHands 연동 PoC(WBS 5.1.1, ~10/23)가 제출보다 늦다. 수신·중단·대체 종료 방식은 아키텍처·인터페이스 설계서에서 확정 |
| 6 | 언어·타입 표기 | Python 타입 표기 | 학습 파이프라인이 Python(pandas·scikit-learn)이다. 대시보드도 Python — Streamlit 으로 정했다(계획서 IS-01, WBS 5.1.3 기술 선정 2026.10.31). 1.0 까지는 "기술 선정 뒤"였다 |
| 7 | 의도 범주 목록 | 탐색 · 실행 · 편집 · 사고 · 기타 + **미분류** | 명세서·요구사항은 범주 이름을 정하지 않았다. 사전 검증(`src/compare_dist.py:69`, search·shell·edit·think·other)의 다섯 범주를 따르고, 020-01 대안 가의 미분류(사상표에 없는 도구)를 더했다 |
| 8 | 미개입 STOP 의 통보 대상 | 운영자(`OperationDashboard.notify`) | 020-02 대안 나는 "판정 결과만 기록·통보"라고만 적었다. 중단 실패 통보(`QUR.INT.001`)가 운영자이고, 권고 전용 모드를 지켜보는 쪽도 운영자다(030-01 대안 가) |
| 9 | 판정 시점의 위치 | 정책이 아니라 모델의 학습 조건(`PredictionModel.timepoint`) | 임계값 곡선이 시점별 모델에 묶여 있다. 운영자는 비용과 미개입 비율만 정한다(030-01) |

### 1.6 → 1.7 에서 바뀐 것 (11/15 — 인터페이스 설계서 1.0 외부 검토 ② · ③, 사용자 결정)

> 검토 ②: "확인 정책 변경 성공과 실제 실행 종료 완료는 서로 다르다. 클래스 설계서는 중단 성공 시 즉시 record_end 를 호출해, 실제 종료 전에 중단 성공으로 기록할 수 있다." 검토 ③: "run_record 에 판정에 쓴 모델 버전이 없어, 모델이 교체되면 과거 실행이 어느 모델로 판정됐는지 알기 어렵다."

- **② 무엇이 문제였나**: 대체 종료(`force_stop`)는 확인 정책을 바꿔 *다음* 행동을 붙잡는 방식이다(인터페이스 설계서 3.5). `True` 는 그 설정이 걸렸다는 뜻일 뿐 실행이 멈춘 것이 아닌데, `ExecutionController.stop` 은 `True` 를 받자마자 `record_stop(natural_end=False)` · `close(중단)` · `record_end(중단됨)` 을 했다. 설정 뒤에도 think · finish 는 확인 대상이 아니라 그대로 돈다 — 붙잡기 전에 에이전트가 finish 로 스스로 끝나면 실제로는 자연 종료(020-03 대안 나, 절감 0)인데 기록은 중단 · 절감 n 스텝으로 남는다.
- **② 어떻게 고쳤나**: 세 상태를 나눴다. ⓐ 설정만 걸림 — `force_stop` 이 `True` 면 `ExecutionController` 는 `MonitorSession.stop_pending` 만 `True` 로 두고 아무것도 기록 · 마감하지 않는다. ⓑ 붙잡아 거절 · 닫음 — 어댑터가 종료 사건을 종료 상태 '중단됨'으로 넘긴다. ⓒ 붙잡기 전에 스스로 끝남 — 어댑터가 그 종료 상태(submit 등)로 넘긴다. ⓑ · ⓒ 는 `AgentMonitor.on_end` 가 가른다: '중단됨'이면 `record_stop(natural_end=False)` · `close(중단)`, 아니면 `record_stop(natural_end=True)` · `close(실행 종료)`, 둘 다 이어서 `record_end`. 정상 중단(pause)은 그대로 둔다 — pause 로 멈춘 실행은 종료 사건이 오지 않아(docs/17 PoC) 기다릴 수 없고, pause 는 그 자리에서 상태가 paused 로 확인된다(인터페이스 3.4). 대체 종료는 대화를 닫으므로 실행 루프가 돌아와 종료 사건을 넘길 수 있다 — 기다릴 수 있는 쪽만 기다린다. 그림: SD 020-01 · 020-03 · 020-04.
- **② 버린 안**: ① `force_stop` 이 대화가 닫힐 때까지 기다렸다 돌려주기 — 판정 콜백 안에서 부르므로 기다리는 동안 에이전트도 멈추고, 콜백이 돌아가야 다음 행동이 확인 대기로 들어가 교착이 된다. ② 지금처럼 먼저 기록하고 종료 사건에서 고치기 — `record_end` 를 다시 부르면 종료 상태 · 궤적만 고치고 마감 사유 · 절감은 안 바뀌어(한 번 적으면 바꾸지 않는다), 고치려면 덮어쓰기 규칙을 새로 만들어야 하고 그 사이 화면에 틀린 절감이 보인다. ③ 마감 사유에 '대체 종료 대기' 값을 더하기 — 화면 필터 · 표시 이름 · 재학습 제외 규칙이 모두 이 값을 알아야 한다. 세션 안의 표시(bool) 하나로 충분하다.
- **③ 어떻게 고쳤나**: `PredictionModel.version`(판 이름 — 인터페이스 설계서 4.5 의 판 디렉터리 이름) → `Decision.model_version` → `RunRecord.model_version`. `record_decision` 이 적는다. 판정 없이 끝난 실행은 비운다(확률 · 판정 시점과 같다). 사상표 판은 따로 두지 않는다 — 판 디렉터리가 학습에 쓴 사상표 사본을 담고 만든 뒤 고치지 않으므로(인터페이스 4.5), 모델 판 이름이 사상표까지 가리킨다.
- **① 함께 고친 것**: `TrajectoryManager.parse_steps` 의 "실행 결과" → "실행 결과 길이"(요구사항정의서 1.6 SWFR.DAT.001 — 실행 결과는 원문이 아니라 길이 · 오류 여부만 저장한다. `Step.obs_len` 은 처음부터 길이였다).

### 1.5 → 1.6 에서 바뀐 것 (11/13 — 교수 피드백: 검증셋과 시험셋을 나눔, 사용자 결정)

> 피드백: "임계값 · 판정 시점 · 후보 모델을 선택하는 데 사용하는 평가셋과 최종 성능 검증용 시험셋을 구분할 필요가 있다. 같은 평가셋으로 임계값을 최적화하고 모델 교체까지 결정하면 해당 자료에 과적합될 수 있다."

- **무엇이 문제였나**: `split_by_repo` 가 학습셋 · 평가셋 둘로만 나눴고, 그 평가셋 하나로 AUC 측정(`evaluate`) · 임계값 최적화(`best_threshold`) · 판정 시점 선택(`analyze`) · 첫 운영 모델 선택 · 재학습 교체 판단(`update`)을 모두 했다. 고른 자료로 성능을 말하므로 화면에 보이는 절감 · 오중단과 보고하는 AUC 가 실제보다 좋게 나온다.
- **어떻게 고쳤나**: 저장소 단위 3분할(학습셋 · 검증셋 · 시험셋). 고르는 일은 전부 검증셋에서 하고(`evaluate` 기본값 · `compare` · `analyze` · `curve_for` · `best_threshold` · `update` 의 비교), 시험셋은 고른 뒤 두 곳에서만 쓴다 — `evaluate(subset="test")` 의 최종 AUC 와 새 오퍼레이션 `DecisionCriteriaAnalyzer.measure_on_test` 가 다시 재는 운영 곡선의 수치. 곡선이 어느 묶음의 수치인지는 `ThresholdCurve.measured_on` 으로 가린다. 운영자 화면(`PolicyManager.preview`)이 읽는 운영 곡선은 시험셋 수치다. 그림: SD 010-04 · 05 · 06 · 07, 클래스도는 정의를 따라 다시 그려진다.
- **요구사항과의 관계**: SWFR.EVL.001 의 "학습셋과 평가셋"은 그대로 성립한다 — 평가셋이 검증셋과 시험셋으로 다시 나뉜 것이고 셋 다 저장소 단위다(요구사항정의서 1.5 용어 정리). SWFR.MGT.002 "동일한 분할로 비교"도 그대로다(검증셋).
- **되돌린 것**: WBS 4.2.3 은 처음에 "학습 · 검증 · 시험"이었는데 10/31(WBS 1.1)에 요구사항 문구(학습셋 · 평가셋)에 맞춰 2분할로 고쳤다. 그때 본 것은 "저장소 단위인가"였고 "고르는 자료와 확인하는 자료가 같은가"는 보지 않았다. 3분할로 되돌리되 저장소 단위는 유지한다(WBS 1.5).
- **버린 안**: ① `CurvePoint` 에 검증셋 · 시험셋 수치를 둘 다 두기 — 속성이 셋 늘고, 고르지 않은 후보의 시험셋 수치까지 계산돼 그것을 보고 고를 길이 열린다. 그래서 계산 시점을 나눴다(오퍼레이션 하나 · 속성 하나). ② `evaluate` 의 기본을 시험셋으로 — 010-05 는 특징 · 모델을 바꿀 때마다 도는데 그때마다 시험셋을 보면 시험셋이 선택에 쓰인다. ③ 2분할을 두고 임계값만 교차검증으로 — 판정 시점 · 모델 선택 · 교체 판단이 여전히 같은 평가셋에 남는다.
- **남는 것**: 재학습을 되풀이하면 반영할 때마다 시험셋 수치를 본다. 반영 판단에는 쓰지 않지만(검증셋), 시험셋 수치가 나쁘다고 반영을 물리기 시작하면 같은 문제가 된다 — `update` 설명에 "시험셋 수치는 반영 판단에 쓰지 않는다"를 적었다. 세 묶음의 비율은 정하지 않았다(`EvaluationReport.split` 에 기록하는 조건).

### 1.4 → 1.5 에서 바뀐 것 (11/13 — 완성 문서 8종 정합성 검토, 사용자 결정)

> 클래스 · 속성 · 오퍼레이션 · 그림은 바뀌지 않았다. 설명 칸의 인용과 용어만 고쳤다.

- **인용 정정 2곳**: `ModelTrainer.select_samples` 의 "(SS_UCD_010-04 기본 1~3)" → "기본 2 — 제외 기준은 SS_UCD_010-02 대안 가". 유스케이스 명세서 1.1 이 운영 데이터 제외 3건(라벨 미확인 · 판정 불가 마감 · 비정상 종료)을 010-04 기본 시나리오에서 010-02 대안 가로 되돌려, 010-04 의 기본 1~3 은 이제 "실행 · 검증 통과분 선택 · 기준 모델 학습"이다. `Decision.holdout_ratio` 의 "(SS_UCD_020-04 기본 3)" → "기본 4" — 미개입 표본 여부 · 비율 기록은 기본 4)이고 기본 3)은 절감 효과 계산이다(`RunRecord` ※ 의 "기본 2~4"는 맞았다).
- **"종료 사유" = 마감 사유**: 요구사항(SWFR.LOG.001 · LOG.003 · UI.001)과 유스케이스 기본 시나리오는 "종료 상태 및 종료 사유", 유스케이스 대안 시나리오와 이 문서는 "마감 사유"(`close_reason`)라고 써서 둘이 같은 것인지가 어디에도 없었다. 같은 것으로 정했다(요구사항정의서 1.4 용어 정리에 정의). `RunRecord.close_reason` 설명에 한 줄, `show_runs` 설명의 "종료 사유"에 "(마감 사유)"를 달았다. 버린 안: 종료 사유를 별도 속성(에이전트 쪽 종료 이유 글)으로 두기 — `RunRecord` 와 화면 표에 칸이 하나 늘고, 그 값을 줄 곳(SDK)이 정해져 있지 않다.
- **"도구별 카운트" → "의도 범주별 카운트"**(`FeatureState` ※): 요구사항 SWFR.MON.002 문구를 옮겨 적은 것이었는데 속성은 처음부터 `category_counts`(의도 범주별)다. 이름이 다른 도구도 의도가 같으면 한 범주로 세기 때문이다(결정 4 · 7). 요구사항 1.4 · 유스케이스 명세서 1.3 이 문구를 고쳐 따라 고쳤다.
- `HistoryManager.records` 의 "아키텍처 · DB 설계에서 정한다" → "아키텍처 설계서와 인터페이스 설계서(이력 데이터 설계)". DB 설계서는 이 과정 산출물에 없고, 표 구성은 WBS 5.1.7(인터페이스 및 이력 데이터 설계)의 몫이다. `Trajectory.close_reason` 의 값 목록에 빠져 있던 "실행 종료"를 더했다(`MonitorSession.close_reason` 이 옮겨 적히는 값이라 목록이 같아야 한다).

### 1.3 → 1.4 에서 바뀐 것 (11/06 — 첫 운영 모델 설정을 010-06 으로, 사용자 결정)

> 유스케이스 명세서 1.2 를 따른 것이다. 클래스 · 오퍼레이션은 새로 생기지 않았다 — 이미 있는 `curve_for` · `set_model` · `load_curve` 를 010-06 그림에 그렸다.

- **왜**: 첫 운영 모델을 올리는 절차가 어느 유스케이스에도 없었다(이 문서 `set_model` 비고가 "아키텍처 설계서에서 정한다"로 넘겼다). 아키텍처 설계서 0.1 은 이를 유스케이스 밖 운영 절차로 두었으나, 유스케이스 020-02 의 전제조건 "예측 모델과 판정 시점이 설정되어 있어야 한다"를 만드는 유스케이스가 없고, 분석 담당자가 후보 곡선을 비교해 고르는 판단이 들어가는 업무라 010-06 의 마지막 단계로 넣었다(사용자 결정, 아키텍처 결정 대기 D-10 (다)). 사상표 등록은 설정 파일 편집이라 유스케이스 밖 설정 절차로 남겼다.
- **SS_SD_010-06**: 끝에 opt [운영할 모델을 고른 경우] — 후보마다 `curve_for` → `set_model` → `load_curve`. 명세서 010-06 대안 나(고르지 않으면 생략)와 맞춰 opt 로 감쌌다. `set_model` 이 False 인 경우(판정 시점 불일치, 명세서 대안 다)는 그리지 않았다 — 반환값 설명에 이미 있다.
- **SS_DCD_010-06** 에 `DecisionEngine` · `PolicyManager`(이름만), 목록의 두 클래스 관련 유스케이스에 010-06, `set_model` · `load_curve` 설명의 첫 운영 근거를 010-06 으로.
- 버린 안: 첫 모델 등록을 새 유스케이스로 따로 세우기 — 010-06 이 "권장 조합 기록"에서 끝나므로 그 뒤 한 단계로 붙이는 편이 흐름이 이어지고 문서 변경이 적다.

### 1.2 → 1.3 에서 바뀐 것 (11/06 — 유스케이스 명세서 인용 출처 정정, 사용자 지시)

> 설계 구조와 내용은 바꾸지 않았다. 출처 표기 두 곳만 고쳤다.

- **두 비고가 명세서에 없는 문장을 근거로 들고 있었다.** `DecisionEngine.set_model` 의 "자동 반영 여부는 아키텍처 설계서에서 정한다(SS_UCD_010-07 구현 시 고려 사항)"와 `EvaluationReport` ※ 의 "값과 측정 조건을 반드시 함께 남긴다(SS_UCD_010-05 구현 시 고려 사항)"다. 두 문장은 9/19 비교초안(html)의 구현 시 고려 사항에는 있었지만, 팀이 확정해 실제 제출한 명세서 1.0 docx 에서 이미 빠졌고 편집본 1.1 에도 없다(git 30a7221 의 1.0 docx · 현재 편집본으로 확인). 이 문서는 10/09~10 에 초안 문장을 보고 썼다.
- `set_model`: 출처 괄호만 지웠다. 아키텍처 설계서로 넘긴다는 결정 자체는 이 문서의 결정이고(0.5 "010-07 모델 교체"), 아키텍처 설계서 0.1 이 답했다(1.7 ③, 결정 대기 D-2).
- `EvaluationReport` ※: 근거를 실제 이유인 재학습 비교(SWFR.MGT.002 "동일한 분할로 비교")로 바꿨다 — 같은 비고의 둘째 문장이 이미 그 이유였다.
- 버린 안: 명세서에 두 문장을 되살리기 — 제출본과 더 멀어지고, 분석 문서에 설계 단계로 넘기는 말을 다시 넣게 된다.
- 아래 0.5 절의 "명세서대로 아키텍처 설계서로 넘겼다", 4차 절의 "명세서 010-05 가 '값과 측정 조건을 반드시 함께 기록'하라는데"는 당시(초안 기준) 판단의 기록이라 그대로 둔다.

### 1.1 → 1.2 에서 바뀐 것 (11/01 — 컴포넌트 설계서 외부 피드백 반영)

> 설계 구조는 바꾸지 않았다. 컴포넌트 설계서 0.4 와 같은 문장을 `IntentMapper.load` 에 더했다.

- **`IntentMapper.load` 에 사상표 변경 적용 기준.** "운영 중 추가·수정"이 결정 4(오프라인과 온라인이 같은 정의)와 충돌했고, 특징 일치 검사는 평가(`ModelEvaluator.evaluate`) 때만 돌아 운영 중 변경을 잡지 못한다. 세션 유지는 세션별 모델·곡선 고정(0.5)과 맞춘 것이다. 학습 궤적의 특징값을 바꾸지 않는 변경(학습 궤적에 없던 도구 추가)은 재학습이 필요 없다.
- `OperationDashboard.notify` 는 고칠 것이 없다 — 비고가 이미 "확정은 아키텍처 설계서"다. 단정이 남아 있던 컴포넌트 설계서 사후조건만 고쳤다.

### 1.0 → 1.1 에서 바뀐 것 (10/31 — 확정된 사실과 요구사항 1.2 · 1.3 반영)

> 설계 구조(클래스 · 오퍼레이션 · 관계 · 그림)는 바꾸지 않았다. 1.0 제출 뒤 확정된 사실과 늘어난 요구사항 ID 를 문장에 이었다.

- **IS-01 · IS-03 확정**(WBS 5.1.3, 2026.10.31 임희수 선정 · 팀 확정): 결정 6 의 "대시보드 언어는 기술 선정 뒤"를 Streamlit(Python)으로, `HistoryManager.records` 의 "저장 방식은 아키텍처 · DB 설계"를 SQLite(실행 기록) + JSONL(궤적)으로, `OperationDashboard` 비고를 Streamlit 과 그에 따른 `notify` 방식(저장소 경유, 확정은 아키텍처)으로 바꿨다.
- **요구사항 1.2 의 SW 요구사항 3건**을 이미 있던 오퍼레이션에 이었다 — SWFR.DAT.004 → `TrajectoryManager.load` · `reload_failed`, SWFR.QUA.003 → `QualityValidator.validate_all`(검증 시점 · 재현성), SWFR.LOG.003 → `HistoryManager.record_*`(기록 시점). SWIR.INT.001 의 종료 사건(종료 상태) 수신은 `HarnessAdapter.subscribe` 에 적었다. 새 오퍼레이션은 필요 없었다.
- **요구사항 1.3**(SFR.MGT.002 비교 기준 = 현재 정책 비용의 기대 손익)은 이 문서 0.5 재검토 6차 "운영에 올릴 모델은 곡선으로 고른다"의 결정에 요구사항 문구를 맞춘 것이라, `DatasetUpdater.update` 에 근거 ID 만 더했다.
- 근거 문서는 편집본 기준이다(`docs/AWES-*` — 요구사항 1.3, 유스케이스 1.1, 컴포넌트 설계서 0.3).

### 0.4 → 0.5 에서 바뀐 것 (10/10 팀원 검토 반영)

팀원이 시퀀스도 흐름을 검토해 "문제가 확실한 것(A항목)"을 docx 에서 고쳤고, 그 내용을 md 로 옮겼다. 원본은 계속 이 md 다 — 로컬에서 이어 고치고 나중에 한 번에 올린다(사용자 결정). 그림은 남은 변경과 함께 다시 그린다.

- **010-05 일치 검사**: 이전 그림은 `check_consistency` 가 끝난 뒤에 비교 루프가 실행되고, 스텝 하나를 받는 `update` 가 궤적마다 한 번만 불렸다. 비교를 `check_consistency` 실행 안(activate·deactivate)으로 넣고 `update` 를 안쪽 루프 [관측 구간의 스텝마다]로 감쌌다. 배치·누적 특징값 반환과 "어긋난 항목" 반환을 그렸다. 루프에 라벨만 다는 안은 버렸다 — 정의된 오퍼레이션 호출이 그림에서 사라진다.
- **010-06 판정 기준 도출**: `analyze(timepoints, costs)` 에 데이터를 받는 인자가 없는데 `extract_all(trajs)` 를 불렀다 → `trajs` 를 인자로 더했다(`validate_all`·`extract_all`·`evaluate` 와 같은 방식). 추출기의 시점은 생성할 때만 정해지므로(010-03) 시점 루프 안에서 추출기를 새로 만든다. `extract_all(trajs, timepoint)` 로 바꾸는 안은 버렸다 — 시점을 "생성 시 설정"으로 두는 정의(온라인 추출기와 같은 구조)를 깨야 한다. `train` 반환을 그렸다. `predict_proba` 는 둔다 — `EvaluationReport` 에 확률이 없어 임계값 계산에 필요하다.
- **020-04 감시 이력 기록**: 판정·중단·종료는 서로 다른 시점의 사건인데 한 흐름이라 중단이 늘 일어나는 것처럼 읽혔다. 판정을 opt [판정 수행], 중단을 opt [중단 시도(미개입 아닌 STOP)] 안의 alt [중단됨 또는 자연 종료가 먼저]/[중단 실패]로 나눴다. 중단 실패 분기에 `record_stop_failure` 가 들어갔다. 그림을 나누는 안은 버렸다(결정 3 — 유스케이스마다 한 장).
- **030-01 중단 정책 적용**: `apply(policy)` 에 넘기는 정책 객체를 만드는 곳이 없었다 → `apply(cost, holdout_ratio)` 로 바꾸고 `PolicyManager` 가 곡선에서 임계값을 읽어 `StopPolicy` 를 만든다. 대시보드가 정책을 만드는 안은 버렸다 — 화면이 임계값을 받아 도메인 객체를 조립하게 되고, "임계값은 곡선에서만 읽는다"는 책임이 두 곳으로 갈린다.
- **030-03 운영 통계 확인**: `preview(cost)` 의 비용이 어디서 오는지 없었다 → `current_policy()` 로 정책을 받은 뒤 `preview(policy.false_stop_cost)`. 현재 정책의 곡선 점을 돌려주는 오퍼레이션을 새로 두는 안은 버렸다 — 있는 오퍼레이션 둘로 된다.
- **따라 바뀐 것**: `Trajectory` 의 관련 유스케이스에 010-06, `StopPolicy` 에 030-03 이 늘었다(목록 · 시퀀스도 주요 클래스 · 클래스도). 팀원 수정본은 목록과 클래스도만 고치고 시퀀스도의 주요 클래스 칸을 빠뜨려서 맞췄다 — 관련 유스케이스는 주요 클래스에서 나온다.
- **표기**: 팀원 그림의 활성 막대(`->>+`)는 생성 스크립트가 오퍼레이션 호출로 읽지 못해 대조에서 빠진다. 같은 모양을 `activate`·`deactivate` 줄로 냈다.

**이어서 고친 것** — 팀원이 "확실하지 않다"고 남긴 항목과, 수정본 검토에서 새로 나온 항목. 정할 것 3건은 추천안대로 갔다(10/10 사용자 결정).

- **학습·평가 분할 순서**: 학습(010-04)이 분할 전 전체 특징 표로 하고 분할은 평가(`evaluate` 안)에서 해서, 평가셋 저장소가 이미 학습에 들어가 AUC 와 임계값 곡선이 부풀려졌다(명세서 010-05 가 막으려는 상황, 010-04 대안 가는 "같은 분할로 학습"을 전제). `split_by_repo` 를 공개하고 저장소 이름 + 고정 시드로 정해 늘 같은 분할이 나오게 했다. 학습은 평가셋 저장소를 빼고(010-04 그림에 분할 호출), 010-06 은 평가셋에 대해서만 `predict_proba` 와 `best_threshold` 를 돈다. 그래서 평가한 모델이 그대로 운영 모델이 된다. 버린 안: 맨 앞에서 나눠 학습셋 · 평가셋을 넘기기(인자와 그림 4장이 바뀌고 명세서 010-05 의 "평가에서 분리"와 순서가 어긋남), 평가가 직접 학습(명세서 010-05 전제 "학습된 모델이 있어야 한다"와 어긋남), 특징 표에 분할 칸 저장(표 구조가 바뀌고 분할 결정이 특징 추출에 섞임).
- **일치 검사용 추출기**: `ModelEvaluator` 가 시점이 고정된 추출기를 속성으로 들고 있어, 010-06 시점 루프에서 40 이 아닌 시점의 모델은 일치 검사에서 전부 떨어졌다. 속성을 없애고 `check_consistency` 가 모델의 학습 조건으로 추출기를 그때 만든다(010-05 그림에 생성 메시지). 특징 표의 산출 조건과 학습 조건을 비교하는 일을 살리려고 `dataset` 을 넘긴다 — `FeatureVector` 비고의 "산출 조건은 010-05 일치 검사가 읽는다"와 맞는다.
- **010-07 모델 교체**: 새 모델이 이전 이상일 때 운영에 반영하는 흐름과 오퍼레이션이 없었다(명세서 010-07 종료조건, `UpdateReport.applied`). `DecisionEngine.set_model` 을 두고 끝을 alt [새 모델이 이전 이상]/[낮음]으로 나눴다. 자동 반영할지 사람이 승인할지는 명세서대로 아키텍처 설계서로 넘겼다. 고른 실행마다 `load_trajectory` 를 부르도록 루프를 넣었다(인자가 run_id 하나다).
- **020-01**: 판정 조건을 [판정 시점 도달, 미판정]으로. `decided` 를 True 로 두는 곳이 없어 `decide` 설명에 넣었다(세션당 1회).
- **020-03 실행 중단**: 세 분기가 모두 같은 `record_stop(session, natural_end)` 라 구분이 안 됐다 → 중단됨 · 대체 종료 성공은 `natural_end=False`, 자연 종료가 먼저면 `True`. `force_stop` 반환을 그렸다. 액터가 라이프라인 가운데에 있어 화살표가 관통해서 맨 오른쪽으로 옮겼다. 중단 뒤 마감은 `ExecutionController` 가 `close(중단)` · `close(중단 실패)` 로 바로 한다 — 중단된 실행은 하네스가 종료 사건을 보내지 않을 수 있다(docs/17 PoC: `pause` 로 멈춘 실행은 "일시정지"로 남았다). 그래서 `on_end` 는 이미 마감된 세션의 사유를 바꾸지 않고, `on_step` 은 마감된 세션의 스텝을 세지 않는다. 버린 안: `on_end` 가 마감을 맡기 — 종료 사건이 안 오면 세션이 열린 채 남는다.
- **저장된 궤적 조회**: `TrajectoryManager` 에 저장만 있고 꺼내는 오퍼레이션이 없어, 010-02 · 03 · 06 이 받는 `trajs` 의 출처가 없었다 → `saved_trajectories()` 를 더했다. 그림은 바꾸지 않았다 — 명세서가 "적재된 궤적이 있다"를 전제조건으로 둔다.
- **따라 바뀐 것**: `ModelEvaluator` 의 관련 유스케이스에 010-04, `DecisionEngine` 에 010-07 이 늘었다(목록 · 주요 클래스 · 클래스도). 클래스도 010-05 의 `ModelEvaluator → FeatureExtractor` 는 속성이 없어져 의존으로 바꿨다.

**재검토에서 더 고친 것** — 그림을 다시 뽑은 뒤 처음부터 다시 읽어 찾았다(10/10 사용자 결정).

- **곡선이 모델을 따라가게**: 곡선은 특정 모델의 확률로 만든 것인데(명세서 010-06 발생 빈도 "모델이 바뀔 때마다 재수행"), `PolicyManager` 에 곡선을 넣는 오퍼레이션이 없어 처음 적용도, 모델 교체도 할 수 없었다. 010-07 에서 모델만 바꾸면 운영자 화면의 예상 절감 · 오중단과 적용 임계값이 옛 모델 기준으로 남는다. `PolicyManager.load_curve` 를 두고(적용 중인 정책의 비용으로 임계값을 다시 읽는다), 010-07 반영 분기에서 새 모델로 010-06 을 다시 돌려 모델과 곡선을 함께 바꾼다. **→ 재검토 5차에서 바뀜(아래)** — 010-06 을 다시 돌리는 방식은 궤적이 두 곳에 나뉘어 있어 실행할 수 없었다.
- **모델과 함께 판정 시점도**: 판정 시점은 모델의 학습 조건인데(결정 9) `set_model` 이 감시 쪽 추출기를 말하지 않아, 시점이 다른 모델로 바꾸면 감시 쪽이 옛 시점으로 판정했다. `set_model` 이 새 모델의 조건으로 `AgentMonitor` · `DecisionEngine` 의 추출기를 다시 만들고, 진행 중인 세션은 시작할 때의 모델로 끝낸다(세션 도중에 조건이 바뀌면 누적한 특징값이 새 모델과 맞지 않는다). **→ 재검토 4차에서 바뀜(아래)** — 추출기를 감시 쪽에 하나만 두는 이 구조로는 "진행 중인 세션은 시작할 때의 모델로"를 지킬 수 없었다.
- **중단된 실행의 종료 기록**: 중단 뒤 `on_end` 가 안 올 수 있어서 `ExecutionController` 가 마감하게 했는데, 종료 기록(`record_end`)은 `on_end` 에서만 불려 실행 기록의 스텝 수 · 종료 상태 · 마감 사유와 궤적 저장이 빠졌다(030-02 의 "종료 사유" 칸이 빈다). 중단했으면 `ExecutionController` 가 `record_end(session, 중단됨)` 도 부르고, 나중에 `on_end` 가 오면 종료 상태와 궤적만 고친다. 중단에 실패한 실행은 계속 돌다 끝나므로 `on_end` 에 맡긴다. 부르는 곳이 둘이라는 것은 `record_end` 설명에 적었다 — 020-04 그림에 노트로 달았더니 neutral 테마에서 노트 상자가 검게 칠해지고 글자가 잘려서 뺐다.
- **020-01 그림**: `on_end` 의 `close(reason)` 가 조건 없이 그려져 "이미 마감된 세션은 사유를 바꾸지 않는다"와 어긋나서 opt [아직 마감되지 않음]으로 감쌌다.
- **유스케이스 대안 시나리오 대조**(14건 전부): ① 중복 판별 키가 발생 순번(`Step.index`)이었는데, 명세서 020-01 전제조건은 하네스가 준 스텝 식별자다. 받은 쪽이 순번을 붙이면 같은 스텝이 두 번 와도 번호가 달라 못 거른다 → `Step.step_id` 를 두고 `add_step` 이 그걸로 거른다. ② 휴면 세션이 스텝을 다시 받으면 감시를 재개한다(020-01 대안 다)는 말이 `on_step` 에 없어 넣었다. ③ 자연 종료가 먼저인 실행은 "최종 결과가 관측되었으므로 학습 대상에 포함"(020-03 대안 나)인데 `record_stop` 이 중단 여부를 말하지 않아, 중단된 실행으로 분류돼 빠질 수 있었다 → 중단 여부 False 로 둔다고 적었다. ④ "실행별 상태"(SFR.UI.001)는 판정 결과 · 중단 여부 · 마감 사유로 보이고 판정 전 실행은 목록에 없다고 `show_runs` 에 적었다. 판정 전 실행까지 올리려고 `record_start` 를 두는 안은 버렸다 — 요구사항이 판정 전 표시를 요구하지 않는다(사용자 판단).
- **상세 요구사항 대조**(34행): ① SPR.MON.001 은 "스텝 수신부터 중단 여부 판정까지"를 재라는데 020-01 은 처리 시간 기록을 판정 호출 앞에서 해서 판정 스텝의 판정 시간이 빠졌다 → `record_latency` 를 판정 분기 뒤로 옮겼다. ② QUR.SEC.001(민감정보 저장 금지)이 적재 경로에만 걸려 있어, 온라인 수신 스텝(명령 인자 포함)이 그대로 궤적으로 저장될 수 있었다 → `mask_secrets` 를 공개하고 `record_end` 가 저장 전에 같은 규칙으로 지운다(020-04 그림 · 클래스도에 의존 추가, `TrajectoryManager` 관련 유스케이스에 020-04). 그대로 둔 것: SFR.UI.003 "임계값 또는 비용"은 비용만 받아도 충족, SFR.MGT.001 "재학습하거나 재보정"은 재학습으로 충족.
- **그림 글자 크기**: 010-05 시퀀스도가 5.6pt(0.4 는 7.9pt), 010-06 클래스도가 5.5pt 로 줄었다. 010-05 는 두 줄 라벨을 한 줄로 하고 활성 막대 끝과 겹치는 "어긋난 항목" 반환 화살표를 빼서 6.4pt, 010-06 은 `ThresholdCurve` · `CurvePoint` 의 속성 · 오퍼레이션을 곡선을 실제로 읽는 030-01 장에서 펼쳐서 7.4pt(030-01 은 9.5pt)가 됐다.

**재검토 4차에서 고친 것** — "기록한다고 적은 값이 담길 칸이 있나"를 따로 봤다(10/10 사용자 결정. 지적 원문은 teamctx 로그 10/10 12:14).

- **값은 기록한다고 적었는데 담을 칸이 없던 것**(이전 지적 ②~⑥): ② 온라인 실행의 저장소를 받는 곳이 없어(`on_start` 인자가 세션 ID · 한도뿐) 재학습에서 합친 데이터를 저장소 단위로 나눌 수 없었다 → `on_start(session_id, step_limit, repo)` · `MonitorSession.repo`, `record_end` 가 궤적에 옮긴다. ③ `RunRecord` 에 시각이 `stopped_at` 뿐이라 `DatasetUpdater.update(since)` 가 고를 기준이 없었다 → `ended_at`. ④ `record_decision(decision)` 이 미개입 비율을 기록한다고 적었는데 `Decision` 에 비율이 없었다 → `Decision.holdout_ratio`. ⑤ `record_stop_failure` 가 받은 원인을 둘 칸이 없었다 → `RunRecord.stop_failure_cause`(비정상 종료 표시는 마감 사유 '중단 실패'). ⑥ 명세서 010-05 가 "값과 측정 조건을 반드시 함께 기록"하라는데 `EvaluationReport` 에 기준 시점 · 관측 구간 · 특징 정의 · 모집단과 어느 모델인지가 없었다 → `timepoint` · `window` · `features` · `data_version` · `population`.
- **그대로 둔 것 — 판정 전 실행 표시**(이전 지적 ⑨): 020-01 이해관계자 관심사항 "운영자는 어떤 실행이 감시 중인지 알아야 한다"를 근거로 판정 전 실행도 목록에 올리자는 지적이 나왔으나 두지 않는다. 그 문장은 언제 보여야 하는지를 정하지 않았고, 020-01 기본 시나리오에 운영자가 조작하는 단계가 없으며, SFR.UI.001 도 판정 전 표시를 요구하지 않는다. 판정 시점(40스텝) 이후와 종료 이후의 목록으로 충족한다고 본다(사용자 판단). 020-01 시퀀스도에 운영자가 없는 것도 같은 이유다.
- **궤적을 반복 가능 객체로**(이전 지적 ⑩): 궤적을 주고받는 곳이 모두 `list[Trajectory]` 라 67,074건을 한꺼번에 메모리에 올리는 설계로 읽혔다. 명세서 010-01 구현 시 고려 사항("2GB 라 전량을 메모리에 올릴 수 없다")과 어긋난다. 실제 코드도 묶음 단위로 읽는다(`src/baseline_nebius.py` 의 `iter_batches(batch_size=1500)`). `trajs` 를 `Iterable[Trajectory]` 로 바꾸고, 적재(010-01)는 묶음마다 저장한다. 판정 기준 도출이 시점마다 궤적을 다시 돌므로, `saved_trajectories()` 는 반복할 때마다 처음부터 다시 읽는 객체를 돌려준다고 적었다. 버린 안: 명세서 문장을 고치기 — 제출한 문서이고 문장이 코드와 맞으므로 고칠 이유가 없다. 메모리에 실제로 다 올라가는지는 재지 않았다. 같은 줄의 `sweep_idle` 은 부르는 주체가 없어서, 주기 호출이 필요하고 주체 · 주기는 아키텍처 설계서에서 정한다고 적었다.

- **스텝 한도를 궤적에 남김**(이전 지적 ①): 한도 도달 여부는 한도에 따라 뒤집힌다 — 한도 500으로 돌다 150스텝에 제출한 실행은 "미도달"이지만 학습 데이터 기준(한도 100)이면 "도달"이다(명세서 010-04 "양성률은 운영 조건(예산)의 함수"). 그런데 한도가 `MonitorSession` 에만 있고 저장되는 궤적에는 없어, 재학습(010-07)에 한도가 다른 실행이 섞여도 가려낼 수 없었다. OpenHands SDK 기본 한도가 500이라(docs/17) 실제로 일어날 수 있다. `Trajectory.step_limit` 을 두고 `record_end` 가 세션 한도를 옮겨 적는다. 라벨은 학습 한도(100) 기준으로 읽는다 — 실행 한도가 더 크면 궤적 길이로 다시 매기고(`data/_양성률.txt` 의 재라벨링과 같은 방법), 더 작으면 100까지 갔을지 모르므로 라벨 미확인으로 빼낸다. 시연 에이전트는 한도를 100으로 맞춰 돌리므로(src/poc_openhands.py 가 이미 그렇게 한다) 평소에는 이 규칙이 걸리지 않는다 — 설정이 빠진 실행을 막는 장치다. 학습 한도를 인자로 받게 하는 안은 버렸다 — 한도를 낮춰 다시 학습할 계획이 아직 없고, 받게 하면 `extract_all` 시그니처와 그림 3장이 바뀐다.

- **진행 중인 세션은 시작할 때의 모델로**(이전 지적 ⑦): 문서는 그렇게 적었지만 모델 · 추출기가 `DecisionEngine` · `AgentMonitor` 에 하나씩만 있어서, `set_model` 하는 순간 진행 중인 세션도 새 모델 · 새 판정 시점으로 판정됐다. 명세서 · 계획서에는 진행 중 교체에 대한 말이 없다 — 이 규칙은 0.5 재검토에서 넣은 것이다. 세션이 열릴 때 `DecisionEngine.bind` 가 그때의 운영 모델 · 곡선을 세션에 묶고(`MonitorSession.model` · `curve` · `extractor`), 판정은 세션이 묶은 쌍으로 한다. `AgentMonitor.extractor` · `DecisionEngine.extractor` 는 세션 쪽으로 옮겨 없앴다. 버린 안: 진행 중인 세션이 없을 때까지 교체를 미루기 — 에이전트가 계속 돌면 영영 못 바꾼다.
- **모델과 곡선은 한 쌍으로**(이전 지적 ⑧): 010-07 은 지금 판정 시점으로 모델을 만드는데, 010-06 을 다시 돌려 다른 시점을 권하면 그 시점의 곡선이 들어와 다른 시점 모델의 확률에 임계값이 걸렸다. 또 세션이 옛 모델을 쥐어도 임계값을 `PolicyManager` 에서 그때그때 읽으면 새 곡선 값이 걸린다. `set_model(model, curve)` 로 쌍을 함께 받고 판정 시점이 다르면 바꾸지 않는다(False). 010-07 은 새 모델의 판정 시점으로만 010-06 을 다시 돌린다(명세서 010-06 기본 1 "탐색 범위를 지정") — 시점 자체를 다시 찾는 것은 분석 담당자가 010-06 을 따로 돌릴 일이다. **→ 재검토 5차에서 `curve_for` 로 바뀜(아래)**. 임계값은 세션 곡선에서 **현재 정책 비용**으로 읽어, 운영자의 비용 변경(030-01 "이후 판정에 반영")은 진행 중인 세션에도 그대로 적용된다. 그림: SD 010-07 · 020-01 · 020-02, 클래스도 010-07 · 020-01 · 020-02.

**재검토 5차에서 고친 것** (10/10 사용자 결정)

- **재학습의 곡선은 그 모델로 바로 만든다**: 4차까지 010-07 은 곡선을 "010-06 을 다시 돌려" 만들었는데, 실제로는 돌릴 수 없었다. ① `analyze` 는 궤적을 받는데, 공개 궤적은 `TrajectoryManager` 에, 운영 중 모은 궤적은 `HistoryManager` 에 따로 있고 둘을 합쳐 주는 곳이 없다(`merge` 는 특징 표만 합친다). ② 넘겨준다 해도 `analyze` 는 안에서 모델을 새로 학습해 그 모델로 곡선을 만드므로, 곡선이 `set_model` 에 넘기는 바로 그 모델의 것이라는 보장이 없다(`set_model` 은 판정 시점만 대조한다). `DecisionCriteriaAnalyzer.curve_for(model, dataset, costs)` 를 공개로 두었다 — 합친 특징 표를 학습과 같은 분할로 나눠 평가셋에 그 모델로 확률을 내고, 비용마다 임계값을 구한다. 궤적이 필요 없고 곡선은 교체할 모델의 것이다. `analyze` 도 시점마다 같은 `curve_for` 를 써서 곡선 만드는 방법이 한 곳에 있다(010-06 그림은 activate 로 그 안을 보인다). 명세서 010-06 발생 빈도 "모델이 바뀔 때마다 재수행"은 곡선(비용별 임계값)을 새 모델로 다시 만드는 것으로 충족한다고 본다 — 판정 시점 탐색까지 다시 하는 것은 분석 담당자가 010-06 을 따로 돌릴 일이다. 버린 안: 두 저장소의 궤적을 합쳐 `analyze` 에 넘기기 — ②가 남고, 특징을 이미 뽑아 둔 것을 다시 뽑는다.

**재검토 6차에서 고친 것** (10/10 사용자 결정)

- **재학습이 운영 모델을 받는 길**: 010-07 에는 운영 모델에서 나오는 값이 셋 필요하다 — 비교할 이전 모델(`compare(models, …)`), 신규 실행의 특징을 뽑을 판정 시점 · 관측 구간(기존 학습 데이터와 같은 조건이어야 합칠 수 있다), 새 곡선의 비용 목록(`curve_for(…, costs)`). 그런데 운영 모델 · 곡선은 `DecisionEngine` 의 비공개 속성이라 꺼낼 길이 없었다(5차에 고친 "궤적의 출처"와 같은 종류). `DecisionEngine.operating_pair()` 를 두고 010-07 의 [충분] 분기 처음에 부른다. 버린 안: `DatasetUpdater` 가 운영 모델을 따로 들고 있기 — 운영 모델이 두 곳에 생겨 어긋날 수 있다.
- **특징 표의 저장소 칸**: `split_by_repo` 는 특징 표에서 저장소를 읽어야 하는데 `extract_all` 설명이 "특징값 · 라벨 · 산출 조건"뿐이었다. 궤적 ID · 저장소 칸을 명시했다.

**재검토 7차에서 고친 것** (10/10 사용자 결정)

- **운영에 올릴 모델은 곡선으로 고른다**: 6차까지 모델 비교는 AUC 였다(`compare` → "새 모델이 이전 이상"). 그런데 시스템이 실제로 하는 일은 "비용 → 임계값 → 끊기"라, 운영에서 중요한 것은 그 비용에서의 절감과 오중단이다. AUC 는 모든 임계값에 걸친 순위 성능이라 이것을 직접 말하지 않고, AUC 가 같아도 운영 비용에서 결과가 다를 수 있다. 또 첫 운영 때 곡선은 010-06 `analyze` 가 안에서 기본 모델(로지스틱)로 학습한 모델의 것이라, 010-04 대안 가의 비교 끝에 다른 모델을 운영하면 로지스틱 곡선이 그 모델 확률에 걸렸다(`set_model` 은 판정 시점만 대조해 못 잡는다). 후보마다 `curve_for` 로 자기 곡선을 만들어 같은 비용에서 기대 손익(`CurvePoint.expected_gain`)으로 비교하고, 고른 모델의 곡선을 그대로 운영 곡선으로 쓴다 — 짝이 저절로 맞는다. 비교 비용: 재학습은 지금 정책의 비용(`current_policy()`), 첫 운영은 정책이 아직 없으므로 비용 범위 전체를 나란히 보고 분석 담당자가 고른다(곡선은 비용에 따라 우열이 바뀔 수 있다). AUC 는 지금처럼 재서 기록한다(SPR.MOD.001, 명세서 010-05 대안 나 "모델별 AUC 를 함께 기록하여 비교"). 명세서는 비교를 AUC 로 적었지만 요구사항(SFR.MOD.002 · SFR.MGT.002)은 "성능"이라고만 해서 곡선 기준과 어긋나지 않는다 — 명세서 표현과 다른 이유가 이것이다. 버린 안: AUC 비교 유지 — 운영점의 성패를 못 보고 짝 문제가 남는다. 재학습도 비용 범위 전체로 비교 — 운영자가 이미 비용을 정했으므로 그 비용에서의 우열이 반영 판단에 맞다.

**재검토 8차에서 고친 것** (10/10 사용자 결정)

- **분할이 데이터가 늘어도 그대로**: `split_by_repo` 는 "같은 데이터면 같은 분할"까지만 보장했다. 재학습은 늘어난 합친 표 위에서 이전 모델과 새 모델을 비교하는데, 저장소 묶음을 다시 섞는 방식이면 이전 모델이 학습 때 본 저장소가 평가셋으로 넘어가 이전 모델 점수가 부풀고 새 모델이 부당하게 탈락한다(SFR.MGT.002 판단이 틀어진다 — AUC 든 곡선이든 같다). 저장소마다 이름의 해시로 소속을 정해 데이터가 늘어도 기존 저장소의 소속이 바뀌지 않는다고 적었다.

**재검토를 멈춘 기준** (10/10 9차) — 4차부터 매 차례 새 지적이 나왔는데, 5~7차는 대부분 앞 차례의 수정에서 이어진 것이었고 8차는 구현 방식 수준까지 내려왔다. 그래서 클래스 설계서에서 고칠 것은 **명세서 · 요구사항과 어긋나거나, 그린 흐름이 실제로 실행되지 않는 것**으로 한정했다. 9차에서 이 기준으로 유스케이스 14건의 흐름(010-07 은 단계별로)과 명세서 종료조건을 다시 봤고 해당 0건이다. 그보다 아래 — 첫 운영 모델을 올리는 절차, `sweep_idle` 주기, 하네스가 저장소 · 한도를 주는 방식, 저장 방식, 해시 분할의 구체 방법 — 은 아키텍처 · 인터페이스 설계서와 구현에서 다룬다.

**그림 글자 크기는 그대로 둔다** (10/10 사용자 판단) — 7pt 미만이 10장이고 가장 작은 것은 SS_DCD_020-02 4.6pt · SS_SD_010-07 5.0pt 다(쪽 너비에 맞춘 추정값). 그림이 2배 해상도로 들어가 문서 크기 기준 약 440~470dpi 라 화면에서 확대하면 잘 읽히고, 인쇄 제출 계획이 없다. 0.1 의 "4~6pt 라 못 읽었다"는 서브시스템별로 한 장에 12~17개를 넣던 때의 판단이다. 인쇄본이 요구되면 그 두 쪽만 가로 방향으로 돌린다(폭 약 1.4배 → 6.5~7pt).

### 0.3 → 0.4 에서 바뀐 것 (10/09)

- `DecisionCriteriaAnalyzer` 에 SFR.DEC.002 비고를 달았다. 검토 중 "DEC 요구사항 ID 가 이 문서에 없어 15주차 추적서에서 끊긴다"는 지적이 나왔다. 그룹 기준 인자를 넣는 안은 버렸다 — 도전 과제라 구현 여부가 정해지지 않았고, 그룹별로 나눈 데이터에 지금 클래스로 같은 분석을 돌리면 되므로 새 요소가 필요 없다. 그래서 일부러 뺐다는 사실과 이어질 클래스만 남겼다(사용자 결정). 이유가 없으면 다음 사람도 누락으로 읽는다.

### 0.2 → 0.3 에서 바뀐 것 (10/09 결정 반영)

- **조회 유스케이스 분리**(결정 3): 030-02·03 을 시퀀스도·클래스도 모두 따로 그렸다 — 각 14장. `OperationDashboard` 는 030-02 장에서 펼치고, 030-03 장의 클래스는 모두 다른 장에서 펼친 것이라 이름만 있다.
- `RunRecord` 의 관련 유스케이스에서 030-03 을 뺐다. 통계는 `HistoryManager.stats()` 가 집계해 돌려주고, 030-03 시퀀스도에 `RunRecord` 가 나오지 않는다.

### 0.1 → 0.2 에서 바뀐 것 (10/09 검토 반영)

- **미개입 표본**: "미개입이면 CONTINUE" 를 버렸다. STOP 판정은 그대로 두고 중단만 하지 않는다 — 명세서 020-02 대안 나·020-03 전제조건, `SFR.POL.003`, 계획서 용어 정의(Non-intervention Sample)가 모두 그렇게 적었다. CONTINUE 로 바꾸면 권고 전용 모드에서 모델이 무엇을 끊으려 했는지가 이력에 남지 않는다.
- **판정 시점의 위치**: `StopPolicy.timepoint` 를 없애고 모델의 학습 조건(`PredictionModel.timepoint`)으로 옮겼다. 운영자가 030-01 에서 정하는 것은 비용과 미개입 비율뿐이고, 임계값 곡선은 특정 시점의 모델에 묶여 있다.
- **기준 시점·관측 구간 분리**: `FeatureExtractor.window` 하나였던 것을 `timepoint`·`window` 로 나누고, `FeatureVector` 에 산출 조건을 실었다 — 010-03 기본 1·5, `SWQR.EVL.001`.
- **010-07 선별 기준**: "미개입 표본만" → "라벨이 확인된 실행"(중단된 실행 제외). CONTINUE 실행도 학습 대상이다(020-02 대안 가).
- **020-03 중단 실패**: "재시도" → 대체 종료 수단, 실패 시 원인 기록 + 운영자 통보(`QUR.INT.001`). 자연 종료와 겹치면 절감 0(대안 나).
- **010-04 학습 대상 제외**(기본 1~3), **020-01 미분류 한계·중복 스텝·종료 기록**, **010-01 민감정보 제거**(010-01 구현 시 고려 사항, `QUR.SEC.001`)를 클래스에 넣었다.
- **이름**: `DashboardService` → `OperationDashboard` (계획서 2.3.5 컴포넌트 이름).
- **클래스도**: 서브시스템별 4장 → 양식대로 유스케이스별 13장, ID 도 예시처럼 `SS_DCD_010-01`. 한 장에 클래스 12~17개를 넣으면 쪽 너비에 맞출 때 글자가 4~6pt 로 줄었다. 클래스마다 속성·오퍼레이션은 한 장에서만 펼친다.
- **자료형 7개 추가**: 반환형으로만 쓰이고 정의가 없던 것 — `FeatureState`·`CurvePoint`·`LoadReport`·`ValidationReport`·`EvaluationReport`·`UpdateReport`·`RunRecord`. 필드는 각 유스케이스 종료조건과 `SFR.LOG.001` 에서 가져왔다. `Category` 는 양식 예시처럼 문자열 + 설명으로 바꿔 없앴다.
- **근거 없는 값 제거**: `test_ratio=0.3` (명세서·요구사항·코드 어디에도 없음). 분할 조건은 실험에서 정해 `EvaluationReport.split` 에 기록한다.
- **자동 대조**: 생성 스크립트가 목록↔정의, 시퀀스도 메시지↔오퍼레이션(인자 수 포함), 시퀀스도↔클래스도↔관련 유스케이스, 정의 안의 미정의 타입·빈 설명·타입 없는 파라미터를 대조하고 어긋나면 ⚠ 로 알린다. 0.1 의 불일치 9곳이 이 대조로는 바로 걸린다.

---

## 1. 설계 클래스 목록

| 설계 클래스 ID | 설계 클래스명 | 종류 | 관련 유스케이스 ID |
|---|---|---|---|
| SS_DC_000-01 | Trajectory | 엔티티 | 010-01·02·03·05·06, 020-04 |
| SS_DC_000-02 | Step | 엔티티 | 010-01·03, 020-01 |
| SS_DC_000-03 | IntentMapper | 제어 | 010-03, 020-01 |
| SS_DC_000-04 | FeatureExtractor | 제어 | 010-03·05·06·07, 020-01·02 |
| SS_DC_000-05 | FeatureVector | 엔티티 | 010-03 |
| SS_DC_000-06 | PredictionModel | 제어 | 010-04·05·06, 020-02 |
| SS_DC_000-07 | Prediction | 엔티티 | 020-02 |
| SS_DC_000-08 | FeatureState | 엔티티 | 010-05, 020-01 |
| SS_DC_010-01 | TrajectoryManager | 제어 | 010-01, 020-04 |
| SS_DC_010-02 | QualityValidator | 제어 | 010-02·07 |
| SS_DC_010-03 | ModelTrainer | 제어 | 010-04·06·07 |
| SS_DC_010-04 | ModelEvaluator | 제어 | 010-04·05·06·07 |
| SS_DC_010-05 | DecisionCriteriaAnalyzer | 제어 | 010-06·07 |
| SS_DC_010-06 | ThresholdCurve | 엔티티 | 010-06·07, 020-02, 030-01 |
| SS_DC_010-07 | DatasetUpdater | 제어 | 010-07 |
| SS_DC_010-08 | CurvePoint | 엔티티 | 010-06, 020-02, 030-01·03 |
| SS_DC_010-09 | LoadReport | 엔티티 | 010-01 |
| SS_DC_010-10 | ValidationReport | 엔티티 | 010-02 |
| SS_DC_010-11 | EvaluationReport | 엔티티 | 010-05·07 |
| SS_DC_010-12 | UpdateReport | 엔티티 | 010-07 |
| SS_DC_020-01 | AgentMonitor | 제어 | 020-01·02·04 |
| SS_DC_020-02 | MonitorSession | 엔티티 | 020-01·02·03·04 |
| SS_DC_020-03 | DecisionEngine | 제어 | 010-06·07, 020-01·02·03·04 |
| SS_DC_020-04 | Decision | 엔티티 | 020-02·03·04 |
| SS_DC_020-05 | ExecutionController | 제어 | 020-02·03·04 |
| SS_DC_020-06 | HarnessAdapter | 인터페이스 | 020-01·03 |
| SS_DC_020-07 | HistoryManager | 제어 | 010-07, 020-01·02·03·04, 030-02·03 |
| SS_DC_020-08 | RunRecord | 엔티티 | 010-07, 020-04, 030-02 |
| SS_DC_030-01 | PolicyManager | 제어 | 010-06·07, 020-02, 030-01·03 |
| SS_DC_030-02 | StopPolicy | 엔티티 | 020-02, 030-01·03 |
| SS_DC_030-03 | OperationDashboard | 경계 | 020-02·03, 030-01·02·03 |

31개. 컴포넌트 이름(계획서 2.3.5 · WBS 산출물 칸 — Trajectory Manager · Feature Extractor · Prediction Model · Decision Engine · Agent Monitor · Execution Controller · History Manager · Operation Dashboard)을 그대로 클래스로 살렸다.
관련 유스케이스는 그 클래스가 등장하는 시퀀스도에서 나온다 — 생성 스크립트가 어긋나면 알려 준다.

---

## 2. 시퀀스도

> ID는 `SS_SD_<유스케이스 번호>`. 메시지는 기술서 기본 시나리오의 단계 순서를 따르고, 괄호가 붙은 메시지는 받는 클래스의 오퍼레이션이다(4절에 정의 — 스크립트가 대조한다).

### SS_SD_010-01 궤적 데이터 적재
주요 액터: 분석 담당자, 공개 궤적 데이터셋 · 주요 클래스: TrajectoryManager, Trajectory, Step, LoadReport
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant TM as TrajectoryManager
  actor DS as 공개 궤적 데이터셋
  A->>TM: load(source)
  TM->>DS: 궤적 내려받기
  DS-->>TM: 원본 궤적
  loop 묶음마다(예: 1,500건)
    loop 궤적마다
      TM->>TM: mask_secrets(raw)
      TM->>TM: parse_steps(raw) : list[Step]
      TM->>TM: to_common_schema(raw, steps)
      alt 변환 실패
        TM->>TM: record_failure(trajectory_id, reason)
      end
    end
    TM->>TM: save(trajs)
  end
  TM-->>A: LoadReport
```

### SS_SD_010-02 궤적 품질 검증
주요 액터: 분석 담당자 · 주요 클래스: QualityValidator, Trajectory, ValidationReport
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant QV as QualityValidator
  A->>QV: validate_all(trajs)
  loop 궤적마다
    QV->>QV: check(traj) : 결함 사유
    alt 결함 있음
      QV->>QV: exclude(traj, reason)
    end
  end
  QV-->>A: ValidationReport
```

### SS_SD_010-03 특징 추출
주요 액터: 분석 담당자 · 주요 클래스: FeatureExtractor, IntentMapper, Trajectory, Step, FeatureVector
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant FE as FeatureExtractor
  participant IM as IntentMapper
  A->>FE: 생성(timepoint, window)
  A->>FE: extract_all(trajs)
  loop 궤적마다
    FE->>FE: extract(traj.prefix(timepoint))
    loop 관측 구간의 스텝마다
      FE->>IM: categorize(step)
      IM-->>FE: 의도 범주
    end
    FE->>FE: 7종 계산 · 산출 조건 첨부
  end
  FE->>FE: 특징값과 산출 조건 저장
  FE-->>A: 특징 표
```

### SS_SD_010-04 예측 모델 학습
주요 액터: 분석 담당자 · 주요 클래스: ModelTrainer, PredictionModel, ModelEvaluator
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant MT as ModelTrainer
  participant EV as ModelEvaluator
  participant PM as PredictionModel
  A->>MT: train(dataset, model_type)
  MT->>EV: split_by_repo(dataset)
  EV-->>MT: 학습셋 · 검증셋 · 시험셋
  MT->>MT: select_samples(학습셋)
  MT->>PM: fit(X, y)
  MT->>PM: save(path)
  MT-->>A: PredictionModel
```

### SS_SD_010-05 모델 성능 평가
주요 액터: 분석 담당자 · 주요 클래스: ModelEvaluator, FeatureExtractor, FeatureState, PredictionModel, Trajectory, EvaluationReport
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant EV as ModelEvaluator
  participant FE as FeatureExtractor
  participant PM as PredictionModel
  A->>EV: evaluate(model, dataset,<br/>trajs, subset)
  EV->>EV: split_by_repo(dataset)
  EV->>EV: check_leakage(dataset)
  EV->>EV: check_consistency(dataset, trajs, model)
  activate EV
  EV->>FE: 생성(model.timepoint, model.window)
  loop 표본 궤적마다
    EV->>FE: extract(steps)
    FE-->>EV: 배치 특징값
    loop 관측 구간의 스텝마다
      EV->>FE: update(state, step)
    end
    EV->>FE: finalize(state)
    FE-->>EV: 누적 특징값
    EV->>EV: 산출 조건 · 두 특징값 비교
  end
  deactivate EV
  alt 검사 통과
    EV->>PM: predict_proba(X)
    PM-->>EV: subset 묶음(검증셋 · 시험셋) 확률
    EV->>EV: AUC 측정
  else 검사 실패
    EV->>EV: 평가 중단 · 어긋난 항목 기록
  end
  EV-->>A: EvaluationReport
```

### SS_SD_010-06 판정 기준 도출
주요 액터: 분석 담당자 · 주요 클래스: DecisionCriteriaAnalyzer, FeatureExtractor, ModelTrainer, ModelEvaluator, PredictionModel, ThresholdCurve, CurvePoint, Trajectory, DecisionEngine, PolicyManager
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant DA as DecisionCriteriaAnalyzer
  participant FE as FeatureExtractor
  participant MT as ModelTrainer
  participant EV as ModelEvaluator
  participant PM as PredictionModel
  participant DE as DecisionEngine
  participant PO as PolicyManager
  A->>DA: analyze(timepoints,<br/>costs, trajs)
  loop 시점마다(예: 10스텝 단위)
    DA->>FE: 생성(timepoint, window)
    DA->>FE: extract_all(trajs)
    FE-->>DA: 특징 표(dataset)
    DA->>MT: train(dataset)
    MT-->>DA: PredictionModel
    DA->>EV: evaluate(model, dataset, trajs)
    EV-->>DA: 시점별 AUC(검증셋)
    DA->>DA: curve_for(model, dataset, costs)
    activate DA
    DA->>EV: split_by_repo(dataset)
    EV-->>DA: 학습셋 · 검증셋 · 시험셋
    DA->>PM: predict_proba(검증셋 X)
    PM-->>DA: 검증셋 확률(probs)
    loop 비용마다
      DA->>DA: best_threshold(probs, labels,<br/>timepoint, cost)
    end
    deactivate DA
  end
  DA->>DA: 조합별 기대 손익 비교,<br/>권장 (시점, 임계값)
  DA->>DA: save(curve, path)
  DA-->>A: ThresholdCurve
  opt 운영할 모델을 고른 경우
    loop 후보 모델마다
      A->>DA: curve_for(model,<br/>dataset, costs)
      DA-->>A: ThresholdCurve(검증셋 수치)
    end
    A->>DA: measure_on_test(model,<br/>curve, dataset)
    DA-->>A: 운영 곡선(시험셋 수치)
    A->>EV: evaluate(model, dataset,<br/>trajs, subset=test)
    EV-->>A: 시험셋 AUC(최종 수치)
    A->>DE: set_model(model, curve)
    DE->>PO: load_curve(curve)
  end
```

### SS_SD_010-07 학습 데이터 갱신
주요 액터: 분석 담당자 · 주요 클래스: DatasetUpdater, HistoryManager, RunRecord, QualityValidator, FeatureExtractor, ModelTrainer, ModelEvaluator, EvaluationReport, DecisionCriteriaAnalyzer, ThresholdCurve, UpdateReport, DecisionEngine, PolicyManager
```mermaid
sequenceDiagram
  actor A as 분석 담당자
  participant DU as DatasetUpdater
  participant HM as HistoryManager
  participant QV as QualityValidator
  participant FE as FeatureExtractor
  participant MT as ModelTrainer
  participant EV as ModelEvaluator
  participant DA as DecisionCriteriaAnalyzer
  participant DE as DecisionEngine
  participant PO as PolicyManager
  A->>DU: update(since)
  DU->>HM: list_runs(filter)
  DU->>DU: select_labeled(<br/>records)
  alt 라벨 확인 건 부족
    DU-->>A: UpdateReport<br/>(재학습 안 함)
  else 충분
    DU->>DE: operating_pair()
    DE-->>DU: 운영 모델 · 곡선
    loop 고른 실행마다
      DU->>HM: load_trajectory(<br/>run_id)
    end
    DU->>QV: validate_all(trajs)
    DU->>FE: extract_all(trajs)
    DU->>DU: merge(table)
    DU->>MT: train(dataset)
    DU->>EV: compare(models, dataset, trajs)
    EV-->>DU: 모델별 검증셋 AUC(기록)
    loop 새 모델 · 이전 모델
      DU->>DA: curve_for(model,<br/>dataset, costs)
      DA-->>DU: ThresholdCurve
    end
    DU->>PO: current_policy()
    DU->>DU: 정책 비용에서 두 곡선의<br/>기대 손익 비교(검증셋)
    alt 새 모델이 이전 이상
      DU->>DA: measure_on_test(model,<br/>curve, dataset)
      DA-->>DU: 운영 곡선(시험셋 수치)
      DU->>EV: evaluate(model, dataset,<br/>trajs, subset=test)
      EV-->>DU: 시험셋 AUC(최종 수치)
      DU->>DE: set_model(model, curve)
      DE->>PO: load_curve(curve)
    else 새 모델이 이전보다 낮음
      DU->>DU: 이전 모델 유지,<br/>미반영 사유 기록
    end
    DU-->>A: UpdateReport
  end
```

### SS_SD_020-01 에이전트 실행 감시
주요 액터: AI 코딩 에이전트, 운영자 · 주요 클래스: HarnessAdapter, AgentMonitor, MonitorSession, FeatureExtractor, IntentMapper, FeatureState, DecisionEngine, HistoryManager, Step
```mermaid
sequenceDiagram
  actor AG as AI 코딩 에이전트
  participant HA as HarnessAdapter
  participant MO as AgentMonitor
  participant SE as MonitorSession
  participant FE as FeatureExtractor
  participant IM as IntentMapper
  participant DE as DecisionEngine
  participant HM as HistoryManager
  AG->>HA: 실행 시작
  HA->>MO: on_start(session_id,<br/>step_limit, repo)
  MO->>SE: 생성
  MO->>DE: bind(session)
  DE->>FE: 생성(model.timepoint,<br/>model.window)
  loop 도구 호출마다
    AG->>HA: 스텝
    HA->>MO: on_step(<br/>session_id, step)
    MO->>SE: add_step(step)
    opt 새 스텝(중복 아님)
      MO->>FE: update(state, step)
      FE->>IM: categorize(step)
      alt 미분류 비율 초과
        MO->>SE: close(판정 불가)
      else 판정 시점 도달, 미판정
        MO->>DE: decide(session)
      end
      MO->>SE: record_latency(ms)
    end
  end
  AG->>HA: 실행 종료
  HA->>MO: on_end(session_id,<br/>exit_status)
  alt 대체 종료 대기(stop_pending)
    alt exit_status = 중단됨
      MO->>HM: record_stop(session,<br/>natural_end=False)
      MO->>SE: close(중단)
    else 붙잡기 전에 스스로 끝남
      MO->>HM: record_stop(session,<br/>natural_end=True)
      MO->>SE: close(실행 종료)
    end
  else 아직 마감되지 않음
    MO->>SE: close(reason)
  end
  MO->>HM: record_end(session,<br/>exit_status)
```

### SS_SD_020-02 중단 여부 판정
주요 액터: AI 코딩 에이전트, 에이전트 사용자(숨은) · 주요 클래스: AgentMonitor, DecisionEngine, MonitorSession, FeatureExtractor, PredictionModel, PolicyManager, StopPolicy, ThresholdCurve, CurvePoint, Prediction, Decision, HistoryManager, ExecutionController, OperationDashboard
```mermaid
sequenceDiagram
  participant MO as AgentMonitor
  participant DE as DecisionEngine
  participant FE as FeatureExtractor
  participant PO as PolicyManager
  participant TC as ThresholdCurve
  participant PM as PredictionModel
  participant HM as HistoryManager
  participant EC as ExecutionController
  participant OD as OperationDashboard
  MO->>DE: decide(session)
  DE->>FE: finalize(state)
  FE-->>DE: FeatureVector
  DE->>PO: current_policy()
  PO-->>DE: StopPolicy
  DE->>TC: threshold_for(<br/>policy.false_stop_cost)
  TC-->>DE: CurvePoint(임계값)
  DE->>PM: predict(fv)
  PM-->>DE: 확률, 기여 특징
  DE->>DE: 확률 ≥ 임계값<br/>이면 STOP
  opt STOP
    DE->>DE: draw_holdout(ratio)
  end
  DE->>HM: record_decision(decision)
  alt STOP, 미개입 아님
    DE->>EC: stop(session, decision)
  else STOP, 미개입 표본
    DE->>OD: notify(message)
  end
```

### SS_SD_020-03 실행 중단
주요 액터: AI 코딩 에이전트, 에이전트 사용자(숨은) · 주요 클래스: ExecutionController, DecisionEngine, Decision, MonitorSession, HarnessAdapter, HistoryManager, OperationDashboard
```mermaid
sequenceDiagram
  participant DE as DecisionEngine
  participant EC as ExecutionController
  participant HA as HarnessAdapter
  participant SE as MonitorSession
  participant HM as HistoryManager
  participant OD as OperationDashboard
  actor AG as AI 코딩 에이전트
  DE->>EC: stop(session, decision)
  EC->>HA: send_stop(<br/>session_id, reason)
  HA->>AG: 정상 중단 신호<br/>+ 중단 사유
  HA-->>EC: 결과
  alt 중단됨
    EC->>HM: record_stop(session,<br/>natural_end=False)
    EC->>SE: close(중단)
    EC->>HM: record_end(session, 중단됨)
  else 자연 종료가 먼저 적용
    EC->>HM: record_stop(session,<br/>natural_end=True)
  else 신호 전달 실패
    EC->>HA: force_stop(<br/>session_id)
    HA-->>EC: 성공 여부
    alt 차단 설정 성공
      EC->>SE: stop_pending = True
      Note over EC,SE: 기록 · 마감은 종료 사건 때<br/>(AgentMonitor.on_end, SD 020-01)
    else 종료 불가
      EC->>HM: record_stop_failure(session, cause)
      EC->>SE: close(중단 실패)
      EC->>OD: notify(message)
    end
  end
```

### SS_SD_020-04 감시 이력 기록
주요 액터: AI 코딩 에이전트 · 주요 클래스: HistoryManager, RunRecord, DecisionEngine, ExecutionController, AgentMonitor, Decision, MonitorSession, Trajectory, TrajectoryManager
```mermaid
sequenceDiagram
  participant DE as DecisionEngine
  participant EC as ExecutionController
  participant MO as AgentMonitor
  participant HM as HistoryManager
  participant RR as RunRecord
  participant TM as TrajectoryManager
  opt 판정 수행
    DE->>HM: record_decision(decision)
    HM->>RR: 확률 · 임계값 · 판정 시점 · 기여 특징 ·<br/>미개입 여부 · 미개입 비율 저장
  end
  opt 중단 시도(미개입 아닌 STOP)
    alt 중단됨 또는 자연 종료가 먼저
      EC->>HM: record_stop(session, natural_end)
      Note over EC,HM: 대체 종료는 종료 사건 때<br/>AgentMonitor 가 부른다(SD 020-01)
      HM->>HM: 절감 스텝 = 한도 − 중단 시점<br/>(자연 종료면 0)
      HM->>RR: 중단 여부 · 중단 시각 ·<br/>절감 스텝
    else 중단 실패
      EC->>HM: record_stop_failure(session, cause)
      HM->>RR: 중단 실패 상태 · 원인,<br/>비정상 종료 표시
    end
  end
  MO->>HM: record_end(<br/>session, exit_status)
  HM->>RR: 스텝 수 · 종료 상태 ·<br/>마감 사유 · 종료 시각
  opt 판정 없이 마감
    HM->>RR: 확률 · 판정 시점은 비움
  end
  HM->>TM: mask_secrets(raw)
  HM->>HM: 수신 스텝을 궤적으로 저장
```

### SS_SD_030-01 중단 정책 적용
주요 액터: 운영자 · 주요 클래스: OperationDashboard, PolicyManager, ThresholdCurve, CurvePoint, StopPolicy
```mermaid
sequenceDiagram
  actor O as 운영자
  participant OD as OperationDashboard
  participant PO as PolicyManager
  participant TC as ThresholdCurve
  participant SP as StopPolicy
  O->>OD: open_policy()
  O->>OD: preview_policy(cost)
  OD->>PO: preview(cost)
  PO->>TC: threshold_for(cost)
  TC-->>PO: CurvePoint
  PO-->>OD: 임계값 · 예상 절감 ·<br/>예상 오중단
  O->>OD: apply_policy(cost,<br/>holdout_ratio)
  OD->>PO: apply(cost, holdout_ratio)
  PO->>TC: threshold_for(cost)
  TC-->>PO: CurvePoint
  PO->>SP: 생성(cost, threshold,<br/>holdout_ratio)
  PO->>PO: 정책 저장,<br/>이후 판정에 반영
```

### SS_SD_030-02 감시 결과 조회
주요 액터: 운영자 · 주요 클래스: OperationDashboard, HistoryManager, RunRecord
```mermaid
sequenceDiagram
  actor O as 운영자
  participant OD as OperationDashboard
  participant HM as HistoryManager
  O->>OD: show_runs(filter)
  OD->>HM: list_runs(filter)
  HM-->>OD: 실행별 상태 · 확률 · 중단 여부 ·<br/>종료 상태 · 종료 사유
  O->>OD: show_run(run_id)
  OD->>HM: run_detail(run_id)
  HM-->>OD: 판정 이력 · 기여 특징<br/>(판정 없으면 마감 사유)
```

### SS_SD_030-03 운영 통계 확인
주요 액터: 운영자 · 주요 클래스: OperationDashboard, HistoryManager, PolicyManager, CurvePoint, StopPolicy
```mermaid
sequenceDiagram
  actor O as 운영자
  participant OD as OperationDashboard
  participant HM as HistoryManager
  participant PO as PolicyManager
  O->>OD: show_stats(eval_data)
  OD->>HM: stats()
  HM-->>OD: 전체 실행 수 · 중단 실행 수 ·<br/>절감 스텝(추정값)
  opt 평가 데이터 대상
    OD->>PO: current_policy()
    PO-->>OD: StopPolicy
    OD->>PO: preview(policy.false_stop_cost)
    PO-->>OD: CurvePoint<br/>(정상 실행 오중단 수)
  end
```
> 0.2 까지는 조회 2건을 한 장으로 합쳤다. 10/09 결정 3으로 나눴다 — 각각 메시지가 4~5개라 나누는 품이 거의 없고, 합치면 ID 칸에 ID 가 두 개 들어간다.

---

## 3. 설계 클래스도

※ 유스케이스별로 그렸다. 클래스마다 속성 · 오퍼레이션은 그 클래스가 주로 쓰이는 유스케이스의 한 장에서만 그리고, 다른 장에서는 이름만 점선 상자로 그렸다.

> 아래 mermaid 에는 관계만 적는다. 속성·오퍼레이션은 생성 스크립트가 4절 정의에서 채워 그린다 — 정의를 고치면 그림이 따라온다.
> `:::ext` 는 다른 장에서 펼친 클래스다. 장마다 그 유스케이스 시퀀스도의 주요 클래스가 모두 들어가야 한다(스크립트가 대조).
> `direction` 은 스크립트가 LR·TB 를 둘 다 그려 보고 글자가 더 크게 나오는 쪽으로 고른다.
> 0.1 의 "서브시스템별 3장 + 공통 1장" 은 한 장에 클래스가 12~17개라 쪽 너비에 맞추면 글자가 4~6pt 로 줄었다(10/09 렌더링 실측). 양식대로 유스케이스별로 나누면 한 장에 펼치는 클래스가 0~4개다 — 10/09 결정 2.

| 설계 클래스도 ID | 설계 클래스도명 | 관련 유스케이스 ID |
|---|---|---|
| SS_DCD_010-01 | 궤적 데이터 적재 | 010-01 |
| SS_DCD_010-02 | 궤적 품질 검증 | 010-02 |
| SS_DCD_010-03 | 특징 추출 | 010-03 |
| SS_DCD_010-04 | 예측 모델 학습 | 010-04 |
| SS_DCD_010-05 | 모델 성능 평가 | 010-05 |
| SS_DCD_010-06 | 판정 기준 도출 | 010-06 |
| SS_DCD_010-07 | 학습 데이터 갱신 | 010-07 |
| SS_DCD_020-01 | 에이전트 실행 감시 | 020-01 |
| SS_DCD_020-02 | 중단 여부 판정 | 020-02 |
| SS_DCD_020-03 | 실행 중단 | 020-03 |
| SS_DCD_020-04 | 감시 이력 기록 | 020-04 |
| SS_DCD_030-01 | 중단 정책 적용 | 030-01 |
| SS_DCD_030-02 | 감시 결과 조회 | 030-02 |
| SS_DCD_030-03 | 운영 통계 확인 | 030-03 |

### SS_DCD_010-01 궤적 데이터 적재
```mermaid
classDiagram
  direction LR
  class TrajectoryManager
  class Trajectory
  class Step
  class LoadReport
  TrajectoryManager ..> Trajectory
  TrajectoryManager ..> LoadReport
  Trajectory "1" *-- "*" Step : steps
```

### SS_DCD_010-02 궤적 품질 검증
```mermaid
classDiagram
  direction LR
  class QualityValidator
  class ValidationReport
  class Trajectory:::ext
  QualityValidator ..> Trajectory
  QualityValidator ..> ValidationReport
```

### SS_DCD_010-03 특징 추출
```mermaid
classDiagram
  direction LR
  class FeatureExtractor
  class IntentMapper
  class FeatureVector
  class Trajectory:::ext
  class Step:::ext
  FeatureExtractor --> IntentMapper : mapper
  FeatureExtractor ..> Trajectory
  FeatureExtractor ..> FeatureVector
  IntentMapper ..> Step
```

### SS_DCD_010-04 예측 모델 학습
```mermaid
classDiagram
  direction LR
  class ModelTrainer
  class PredictionModel
  class ModelEvaluator:::ext
  ModelTrainer ..> PredictionModel
  ModelTrainer ..> ModelEvaluator
```

### SS_DCD_010-05 모델 성능 평가
```mermaid
classDiagram
  direction LR
  class ModelEvaluator
  class EvaluationReport
  class FeatureExtractor:::ext
  class FeatureState:::ext
  class PredictionModel:::ext
  class Trajectory:::ext
  ModelEvaluator ..> FeatureExtractor
  ModelEvaluator ..> PredictionModel
  ModelEvaluator ..> Trajectory
  ModelEvaluator ..> EvaluationReport
  FeatureExtractor ..> FeatureState
```

### SS_DCD_010-06 판정 기준 도출
```mermaid
classDiagram
  direction LR
  class DecisionCriteriaAnalyzer
  class ThresholdCurve:::ext
  class CurvePoint:::ext
  class FeatureExtractor:::ext
  class ModelTrainer:::ext
  class ModelEvaluator:::ext
  class PredictionModel:::ext
  class Trajectory:::ext
  class DecisionEngine:::ext
  class PolicyManager:::ext
  DecisionCriteriaAnalyzer ..> FeatureExtractor
  DecisionCriteriaAnalyzer ..> ModelTrainer
  DecisionCriteriaAnalyzer ..> ModelEvaluator
  DecisionCriteriaAnalyzer ..> PredictionModel
  DecisionCriteriaAnalyzer ..> Trajectory
  DecisionCriteriaAnalyzer ..> ThresholdCurve
  ThresholdCurve "1" *-- "*" CurvePoint : points
  DecisionEngine ..> PolicyManager
```

### SS_DCD_010-07 학습 데이터 갱신
```mermaid
classDiagram
  direction LR
  class DatasetUpdater
  class UpdateReport
  class HistoryManager:::ext
  class RunRecord:::ext
  class QualityValidator:::ext
  class FeatureExtractor:::ext
  class ModelTrainer:::ext
  class ModelEvaluator:::ext
  class EvaluationReport:::ext
  class DecisionCriteriaAnalyzer:::ext
  class ThresholdCurve:::ext
  class DecisionEngine:::ext
  class PolicyManager:::ext
  DatasetUpdater ..> HistoryManager
  DatasetUpdater ..> RunRecord
  DatasetUpdater ..> QualityValidator
  DatasetUpdater ..> FeatureExtractor
  DatasetUpdater ..> ModelTrainer
  DatasetUpdater ..> ModelEvaluator
  DatasetUpdater ..> DecisionCriteriaAnalyzer
  DecisionCriteriaAnalyzer ..> ThresholdCurve
  DatasetUpdater ..> DecisionEngine
  DatasetUpdater ..> PolicyManager
  DecisionEngine ..> PolicyManager
  DatasetUpdater ..> UpdateReport
  UpdateReport --> EvaluationReport : comparison
```

### SS_DCD_020-01 에이전트 실행 감시
```mermaid
classDiagram
  direction TB
  class HarnessAdapter
  class AgentMonitor
  class MonitorSession
  class FeatureState
  class Step:::ext
  class FeatureExtractor:::ext
  class IntentMapper:::ext
  class DecisionEngine:::ext
  class HistoryManager:::ext
  HarnessAdapter ..> AgentMonitor
  AgentMonitor "1" o-- "*" MonitorSession : sessions
  AgentMonitor ..> FeatureExtractor
  MonitorSession --> FeatureExtractor : extractor
  AgentMonitor ..> DecisionEngine
  AgentMonitor ..> HistoryManager
  MonitorSession "1" *-- "*" Step : steps
  MonitorSession *-- FeatureState : feature_state
  FeatureExtractor --> IntentMapper : mapper
```

### SS_DCD_020-02 중단 여부 판정
```mermaid
classDiagram
  direction LR
  class DecisionEngine
  class Decision
  class Prediction
  class AgentMonitor:::ext
  class MonitorSession:::ext
  class FeatureExtractor:::ext
  class PredictionModel:::ext
  class PolicyManager:::ext
  class StopPolicy:::ext
  class ThresholdCurve:::ext
  class CurvePoint:::ext
  class HistoryManager:::ext
  class ExecutionController:::ext
  class OperationDashboard:::ext
  AgentMonitor ..> DecisionEngine
  DecisionEngine --> PredictionModel : model
  DecisionEngine --> ThresholdCurve : curve
  MonitorSession --> PredictionModel : model
  MonitorSession --> ThresholdCurve : curve
  ThresholdCurve "1" *-- "*" CurvePoint : points
  DecisionEngine ..> FeatureExtractor
  DecisionEngine ..> MonitorSession
  DecisionEngine ..> PolicyManager
  DecisionEngine ..> StopPolicy
  DecisionEngine ..> Prediction
  DecisionEngine ..> Decision
  DecisionEngine ..> HistoryManager
  DecisionEngine ..> ExecutionController
  DecisionEngine ..> OperationDashboard
```

### SS_DCD_020-03 실행 중단
```mermaid
classDiagram
  direction LR
  class ExecutionController
  class DecisionEngine:::ext
  class Decision:::ext
  class MonitorSession:::ext
  class HarnessAdapter:::ext
  class HistoryManager:::ext
  class OperationDashboard:::ext
  DecisionEngine ..> ExecutionController
  ExecutionController ..> Decision
  ExecutionController ..> MonitorSession
  ExecutionController ..> HarnessAdapter
  ExecutionController ..> HistoryManager
  ExecutionController ..> OperationDashboard
```

### SS_DCD_020-04 감시 이력 기록
```mermaid
classDiagram
  direction TB
  class HistoryManager
  class RunRecord
  class DecisionEngine:::ext
  class ExecutionController:::ext
  class AgentMonitor:::ext
  class Decision:::ext
  class MonitorSession:::ext
  class Trajectory:::ext
  class TrajectoryManager:::ext
  DecisionEngine ..> HistoryManager
  ExecutionController ..> HistoryManager
  AgentMonitor ..> HistoryManager
  HistoryManager "1" o-- "*" RunRecord : records
  HistoryManager ..> Decision
  HistoryManager ..> MonitorSession
  HistoryManager ..> Trajectory
  HistoryManager ..> TrajectoryManager
```

### SS_DCD_030-01 중단 정책 적용
```mermaid
classDiagram
  direction LR
  class PolicyManager
  class StopPolicy
  class ThresholdCurve
  class CurvePoint
  class OperationDashboard:::ext
  OperationDashboard ..> PolicyManager
  PolicyManager --> StopPolicy : policy
  PolicyManager --> ThresholdCurve : curve
  ThresholdCurve "1" *-- "*" CurvePoint : points
```

### SS_DCD_030-02 감시 결과 조회
```mermaid
classDiagram
  direction LR
  class OperationDashboard
  class HistoryManager:::ext
  class RunRecord:::ext
  OperationDashboard ..> HistoryManager
  OperationDashboard ..> RunRecord
  HistoryManager "1" o-- "*" RunRecord : records
```

### SS_DCD_030-03 운영 통계 확인
```mermaid
classDiagram
  direction LR
  class OperationDashboard:::ext
  class HistoryManager:::ext
  class PolicyManager:::ext
  class CurvePoint:::ext
  class StopPolicy:::ext
  OperationDashboard ..> HistoryManager
  OperationDashboard ..> PolicyManager
  OperationDashboard ..> StopPolicy
  PolicyManager ..> CurvePoint
```

**설계상 핵심 두 가지**
- `FeatureExtractor` 는 배치(`extract`)와 누적(`update`→`finalize`)을 **한 클래스에** 두고 `IntentMapper` 를 공유한다. 정의가 한 곳이어야 010-05 의 "학습 파이프라인과 온라인 경로 특징값 일치" 검사가 의미를 갖는다.
- 온라인 쪽은 OpenHands 에 직접 의존하지 않고 `HarnessAdapter` 인터페이스만 본다. PoC 결과가 바뀌어도 고칠 곳이 구현체 하나로 끝나고, 확장(`SCR.EXT.001`) 때 구현체만 더하면 된다.

---

## 4. 설계 클래스 정의

가시성: `+` public · `-` private. 타입은 Python 표기(`DataFrame`·`Series` 는 pandas, `Iterable` 은 typing — 궤적을 묶음 단위로 꺼내 주는 반복 가능 객체). 기본값이 비어 있으면 "없음".

### SS_DC_000-01 Trajectory
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| trajectory_id | + | str | | 궤적 식별자. 운영 데이터는 감시 세션 ID를 쓴다 |
| repo | + | str | | 작업 대상 저장소 — 저장소 단위 분리(SFR.EVL.001)의 기준. 운영 데이터는 실행 시작 때 하네스에서 받은 값(MonitorSession.repo)을 record_end 가 옮겨 적는다 |
| framework | + | str | "openhands" | 출처 프레임워크. 1차 대상은 OpenHands(SCR.EXT.001) |
| steps | + | list[Step] | [] | 스텝 목록(발생 순서) |
| exit_status | + | str | | 에이전트 종료 상태 — submit · max_iter · stuck_loop 등 |
| step_limit | + | int | | 이 실행이 돈 스텝 한도. 공개 데이터셋은 100(데이터셋 전체 공통, 반복 한도 도달 종료 메시지에 적힌 값), 운영 데이터는 감시 세션의 한도(MonitorSession.step_limit)를 record_end 가 옮겨 적는다. 한도 도달 여부는 한도에 따라 뒤집히므로 라벨(label)이 이 값을 본다 |
| close_reason | + | str \| None | None | 감시 세션 마감 사유(운영 데이터만) — 실행 종료 · 판정 불가 · 판정 시점 미도달 · 중단 · 중단 실패(MonitorSession.close_reason 과 같은 값). 종료 상태와는 다른 축 |
| excluded_reason | + | str \| None | None | 품질 검증 제외 사유. 제외는 삭제가 아니다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| label | + | | int \| None | 학습 한도(공개 데이터셋과 같은 100) 기준 라벨. 실행 한도가 같으면 max_iter 이면 1, 그 밖의 종료 상태면 0. 실행 한도가 더 크면 궤적 길이로 다시 매긴다 — 100스텝 이상 갔으면 1(data/_양성률.txt 의 재라벨링과 같은 방법). 실행 한도가 더 작으면 100까지 갔을지 모르므로 None. 중단 등으로 결과를 모를 때도 None(라벨 미확인 — 품질 검증에서 빠진다) |
| prefix | + | k: int | list[Step] | 앞 k개 스텝 — 기준 시점까지의 관측 구간 |

### SS_DC_000-02 Step
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| index | + | int | | 발생 순번(SFR.DAT.001) |
| step_id | + | str \| None | None | 하네스가 준 스텝 식별자(Claude Code 의 tool_use_id, OpenHands 의 이벤트 id) — 온라인 중복 판별 키(SS_UCD_020-01 전제조건). 순번은 받은 쪽이 붙이면 같은 스텝이 두 번 와도 달라지므로 판별 키로 쓰지 않는다. 공개 데이터셋 궤적은 비어 있다 |
| tool_name | + | str | | 도구 종류 |
| args | + | dict | {} | 도구 입력값(명령 인자 포함) |
| obs_len | + | int | 0 | 실행 결과(관측) 길이 |
| is_error | + | bool | False | 오류 여부 |
| received_at | + | datetime \| None | None | 온라인 수신 시각 — 처리 시간 측정(SPR.MON.001)과 휴면 판단에 쓴다 |

### SS_DC_000-03 IntentMapper
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| tool_rules | - | dict[str, str] | | 도구 이름(편집 도구는 하위 명령 포함) → 1차 범주. 설정 파일에서 적재한다(SIR.INT.002) |
| search_verbs | - | set[str] | | 셸 명령의 첫 토큰 중 탐색으로 보는 것. 설정 파일 |
| edit_verbs | - | set[str] | | 셸 명령의 첫 토큰 중 편집으로 보는 것. 설정 파일 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| categorize | + | step: Step | str | 의도 범주(탐색 · 실행 · 편집 · 사고 · 기타 · 미분류)를 돌려준다. 도구 이름으로 1차 범주를 정하고, 셸 도구는 실제로 일하는 첫 토큰, 편집 도구는 하위 명령으로 확정한다(view 는 탐색). 사상표에 없는 도구는 미분류(QUR.INT.001) |
| verb_of | - | command: str | str | 래퍼와 자리 이동을 건너뛴 실제 첫 토큰. 오프라인과 온라인이 같은 규칙을 쓴다 |
| load | + | path: str | | 사상표를 적재한다. 운영 중에도 항목을 추가·수정할 수 있다(SIR.INT.002). 학습 궤적의 특징값이 달라지는 변경은 그 사상표로 재학습한 모델과 함께 적용하고, 진행 중 세션은 시작 때의 사상표를 유지한다. 적용 절차는 아키텍처 설계서에서 정한다 |
※ 범주 목록은 사전 검증에 쓴 다섯 범주(탐색 · 실행 · 편집 · 사고 · 기타)에 사상표 밖 도구를 위한 미분류(SS_UCD_020-01 대안 가)를 더한 것이다. 기타는 자리 이동처럼 의도가 없는 호출이고, 쓰인 의도 범주 수는 탐색 · 실행 · 편집 · 사고만 센다.

### SS_DC_000-04 FeatureExtractor
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| timepoint | + | int | 40 | 기준 시점(스텝 수). 40은 예비 실험값이며 SS_UCD_010-06 결과로 확정한다 |
| window | + | int \| None | None | 관측 구간 길이. None 이면 첫 스텝부터 기준 시점까지(현재 7종). 추세 특징(SFR.FEA.002)은 최근 구간 길이를 지정한다 |
| mapper | - | IntentMapper | | 공통 사상표 — 오프라인과 온라인이 같은 규칙을 쓴다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| extract | + | steps: list[Step] | FeatureVector | 배치 계산(오프라인). 기준 시점까지의 관측 구간만 쓰고 산출 조건을 함께 담는다(QUR.EVL.001) |
| extract_all | + | trajs: Iterable[Trajectory] | DataFrame | 궤적마다 extract 를 돌려 궤적 ID · 저장소 · 특징값 · 라벨 · 산출 조건을 한 행으로 하는 표를 만들고 저장한다(SS_UCD_010-03 기본 5). 저장소 칸은 학습셋 · 평가셋을 저장소 단위로 나누는 기준이다(ModelEvaluator.split_by_repo) |
| update | + | state: FeatureState, step: Step | FeatureState | 스텝 하나를 의도 범주에 대응시키고 누적한다(온라인) |
| finalize | + | state: FeatureState | FeatureVector | 누적 상태를 특징 벡터로 바꾼다. 같은 스텝이면 extract 와 값이 같아야 한다 |

### SS_DC_000-05 FeatureVector
| 속성 | 타입 | 설명 |
|---|---|---|
| intent_categories | int | 쓰인 의도 범주 수 — 탐색 · 실행 · 편집 · 사고 중 관측 구간에서 쓰인 가짓수 |
| exec_ratio | float | 실행 비율 |
| edit_ratio | float | 편집 비율 |
| dup_ratio | float | 동일 명령 반복 비율 |
| error_ratio | float | 오류 발생 비율 |
| obs_len_mean | float | 관측 결과 평균 길이 |
| arg_len_mean | float | 명령 인자 평균 길이 |
| timepoint | int | 산출 조건 — 기준 시점 |
| window | int \| None | 산출 조건 — 관측 구간(None 이면 첫 스텝부터) |
※ 특징 7종의 이름과 순서는 요구사항정의서 SWFR.FEA.001 과 같다. 산출 조건은 SS_UCD_010-05 의 일치 검사가 읽는다.

### SS_DC_000-06 PredictionModel
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| model_type | + | str | "logistic" | 모델 종류. 기준 모델은 로지스틱 회귀(SFR.MOD.002) |
| timepoint | + | int | | 학습 조건 — 기준 시점. 온라인 판정 시점도 이 값을 쓴다 |
| window | + | int \| None | None | 학습 조건 — 관측 구간 |
| data_version | + | str | | 학습 조건 — 학습 데이터 버전 |
| params | + | dict | {} | 학습 조건 — 주요 파라미터 |
| version | + | str \| None | None | 판 이름 — save 가 정하고 load 가 읽는다(형식은 인터페이스 설계서 모델 판). 저장 전에는 None. 판정 기록이 이 값으로 어느 모델의 판정인지 남긴다(RunRecord.model_version) |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| fit | + | X: DataFrame, y: Series | | 학습한다 |
| predict | + | fv: FeatureVector | Prediction | 반복 한도 도달 확률(0~1)과 기여 특징 상위 2~3개를 돌려준다(SFR.MOD.001). 로지스틱 회귀는 계수 × 특징값 항을 기여도로 쓴다 |
| predict_proba | + | X: DataFrame | list[float] | 검증셋 · 시험셋을 한꺼번에 예측한다(SS_UCD_010-05 · 010-06) |
| save | + | path: str | | 모델과 학습 조건을 저장한다 |
| load | + | path: str | PredictionModel | 저장된 모델을 적재한다 — 온라인 판정과 비교 평가에서 쓴다 |
※ 학습 조건(기준 시점 · 관측 구간 · 데이터 버전 · 파라미터)을 모델과 함께 저장한다(SS_UCD_010-04 종료조건, 계획서 8.6). 판정 시점을 정책이 아니라 모델에 두는 이유는 임계값 곡선이 특정 시점의 모델에 묶여 있기 때문이다.

### SS_DC_000-07 Prediction
| 속성 | 타입 | 설명 |
|---|---|---|
| probability | float | 반복 한도 도달 확률 0~1 |
| top_contributions | list[tuple[str, float]] | 기여 특징 상위 2~3개(특징 이름, 기여도) — 판정 근거(SFR.MOD.001) |

### SS_DC_000-08 FeatureState
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| step_count | + | int | 0 | 누적 스텝 수 |
| category_counts | + | dict[str, int] | {} | 의도 범주별 스텝 수(미분류 포함) |
| error_count | + | int | 0 | 오류 스텝 수 |
| dup_count | + | int | 0 | 동일 명령 반복 스텝 수 |
| seen_commands | - | set[str] | 빈 집합 | 이미 나온 명령(도구 · 인자) — 반복 판별용 |
| obs_len_sum | + | int | 0 | 관측 결과 길이 합 |
| arg_len_sum | + | int | 0 | 명령 인자 길이 합 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| unclassified_ratio | + | | float | 미분류 스텝 비율. 한계를 넘으면 세션을 판정 불가로 마감한다(QUR.INT.001) |
※ 온라인 세션의 누적 상태다. 휴면 중에도 유지한다(SFR.MON.002 — 스텝 수 · 의도 범주별 카운트 · 오류 횟수).

### SS_DC_010-01 TrajectoryManager
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| failures | - | list[tuple[str, str]] | [] | 실패 건(궤적 ID, 사유) — 재적재 대상 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| load | + | source: str | LoadReport | 공개 데이터셋에서 내려받아 공통 스키마로 변환 · 저장한다. 실패 건은 건너뛰고 계속한다(QUR.DAT.001) — 처리 · 실패 건수와 실패 목록을 보고한다(SWFR.DAT.004, 요구사항 1.2) |
| mask_secrets | + | raw: dict | dict | 인증정보 · 민감정보를 지운다 — 적재 시점에서 거른다(QUR.SEC.001). 온라인 수신 스텝을 궤적으로 저장할 때도(HistoryManager.record_end) 같은 규칙으로 쓴다 |
| parse_steps | - | raw: dict | list[Step] | 스텝별 도구 종류 · 입력값 · 실행 결과 길이 · 오류 여부를 추출하고 발생 순번을 붙인다(SFR.DAT.001) |
| to_common_schema | - | raw: dict, steps: list[Step] | Trajectory | 프레임워크별 실행 로그를 공통 궤적 스키마로 변환한다(SFR.DAT.002). 스텝 한도(공개 데이터셋은 100)도 함께 채운다 |
| save | - | trajs: Iterable[Trajectory] | | 변환 결과를 묶음 단위로 저장한다 — 묶음마다 부르므로 전량을 모아 두지 않는다. 저장 방식은 아키텍처 설계서에서 정한다 |
| record_failure | - | trajectory_id: str, reason: str | | 실패 건과 사유를 기록한다 |
| reload_failed | + | | LoadReport | 실패 건만 다시 적재한다(대안 나) (SWFR.DAT.004) |
| saved_trajectories | + | | Iterable[Trajectory] | 적재해 둔 궤적을 저장소에서 묶음 단위로 꺼내 주는 반복 가능 객체를 돌려준다 — 전량을 메모리에 올리지 않는다. 반복할 때마다 처음부터 다시 읽으므로 같은 객체를 여러 번 돌 수 있다(판정 기준 도출은 시점마다 다시 돈다). 품질 검증에서 제외된 궤적은 빼고 돌려준다 — 품질 검증(SS_UCD_010-02)은 제외 전에 부르므로 전부 받는다. 품질 검증 · 특징 추출 · 판정 기준 도출이 받는 trajs 의 출처다 |

### SS_DC_010-02 QualityValidator
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| validate_all | + | trajs: Iterable[Trajectory] | ValidationReport | 궤적마다 검사해 결함 건을 제외 · 기록하고 결과를 집계한다. 검증은 적재가 끝난 뒤와 운영 실행이 추가될 때(SS_UCD_010-07) 하고, 같은 입력에는 같은 판정 · 집계가 나와야 한다(SWFR.QUA.003, 요구사항 1.2) |
| check | - | traj: Trajectory | str \| None | 결함 사유를 돌려준다(없으면 None). 스키마 누락 · 스텝 순서 역전 · 종료 상태 누락(SFR.QUA.001), 운영 데이터는 라벨 미확인(한도가 학습 한도보다 작은 실행 포함, Trajectory.label) · 판정 불가 마감 · 비정상 종료도 본다(SFR.QUA.002) |
| exclude | - | traj: Trajectory, reason: str | | 학습 · 평가 대상에서 빼고 사유를 남긴다. 삭제하지 않는다 |

### SS_DC_010-03 ModelTrainer
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| train | + | dataset: DataFrame, model_type: str = "logistic" | PredictionModel | 검증셋 · 시험셋 저장소를 뺀 학습셋(ModelEvaluator.split_by_repo — 평가와 같은 분할)에서 학습 대상을 고른 뒤 모델을 학습하고 학습 조건과 함께 저장한다. 평가한 모델이 그대로 운영 모델이 된다. 비교 모델은 model_type 으로 바꾼다(SFR.MOD.002) |
| select_samples | - | dataset: DataFrame | DataFrame | 라벨 미확인 · 판정 불가 마감 · 비정상 종료 실행(SS_UCD_010-04 기본 2 — 제외 기준은 품질 검증 SS_UCD_010-02 대안 가)과 판정 시점 전에 끝나 특징이 없는 실행을 뺀다 |

### SS_DC_010-04 ModelEvaluator
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| evaluate | + | model: PredictionModel, dataset: DataFrame, trajs: Iterable[Trajectory], subset: str = "validation" | EvaluationReport | 분리 → 누수 검사 → 일치 검사를 통과하면 subset 묶음의 AUC 를 잰다. 기본은 검증셋(validation) — 특징 · 모델 · 판정 시점을 바꿔 가며 되풀이해 재는 수치다. 시험셋(test)은 운영에 올릴 모델을 고른 뒤 한 번 재는 최종 수치에만 쓰고, 그 수치를 보고 모델이나 임계값을 다시 고르지 않는다(SS_UCD_010-05 대안 다). 검사에 실패하면 평가를 멈추고 어긋난 항목만 보고한다(대안 가) |
| compare | + | models: list[PredictionModel], dataset: DataFrame, trajs: Iterable[Trajectory] | list[EvaluationReport] | 같은 분할의 검증셋으로 여러 모델을 평가해 모델별 AUC 를 함께 기록한다(SFR.MOD.002, SS_UCD_010-05 대안 나). 운영에 올릴 모델을 고르는 기준은 AUC 가 아니라 각 모델의 곡선에서 읽은 기대 손익이다 — AUC 는 모든 임계값에 걸친 순위 성능이라 운영 비용에서의 절감 · 오중단을 직접 말하지 않는다(DatasetUpdater.update · DecisionEngine.set_model) |
| split_by_repo | + | dataset: DataFrame | tuple[DataFrame, DataFrame, DataFrame] | 특징 표의 저장소 칸으로 학습셋 · 검증셋 · 시험셋 셋으로 나눈다. 같은 저장소는 한 묶음에만 들어간다(SFR.EVL.001 — 요구사항의 "평가셋"은 검증셋과 시험셋을 합친 것이다). 검증셋은 고르는 데(임계값 · 판정 시점 · 후보 모델 · 재학습 교체 판단), 시험셋은 고른 뒤의 수치 확인에만 쓴다 — 같은 자료로 고르고 그 자료로 성능을 말하면 수치가 실제보다 좋게 나온다. 저장소마다 이름의 해시(고정 시드)로 세 소속을 정하므로 같은 데이터면 언제 불러도 같은 분할이 나오고, 데이터가 늘어도 기존 저장소의 소속은 바뀌지 않는다 — 재학습 비교(010-07)에서 이전 모델이 학습 때 본 저장소가 검증셋 · 시험셋으로 넘어가 이전 모델 점수가 부풀지 않게 하려는 것이다. 세 묶음의 비율은 EvaluationReport.split 에 기록한다(값은 구현에서 정한다). 학습(SS_UCD_010-04)과 평가 · 판정 기준 도출 · 재학습 비교(010-05 · 06 · 07)가 이 분할을 같이 쓴다 |
| check_leakage | - | dataset: DataFrame | list[str] | 판정 시점 이후에만 알 수 있는 정보가 입력에 있는지 검사해 걸린 항목을 돌려준다(QUR.EVL.001) |
| check_consistency | - | dataset: DataFrame, trajs: Iterable[Trajectory], model: PredictionModel | list[str] | 특징 표의 산출 조건(기준 시점 · 관측 구간)이 모델의 학습 조건과 같은지 보고, 그 조건으로 추출기를 새로 만들어 같은 궤적의 배치 특징값과 누적 특징값이 같은지 검사한다(QUR.EVL.001). 추출기를 속성으로 들고 있지 않는다 — 판정 기준 도출(010-06)은 시점마다 다른 모델을 평가한다 |

### SS_DC_010-05 DecisionCriteriaAnalyzer
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| analyze | + | timepoints: list[int], costs: list[float], trajs: Iterable[Trajectory] | ThresholdCurve | 시점마다 특징 산출 · 학습 · 평가(검증셋)로 시점별 성능 · 절감을 재고, 그 시점 모델의 곡선을 curve_for 로 만들어 권장 (시점, 임계값)을 도출한다. 고르는 일이라 시험셋은 쓰지 않는다. trajs 를 시점마다 다시 돌므로 다시 읽을 수 있는 반복 가능 객체(TrajectoryManager.saved_trajectories)를 받는다 — 한 번 돌면 끝나는 생성기를 넘기면 두 번째 시점부터 궤적이 비어 조용히 틀린 곡선이 나온다 |
| curve_for | + | model: PredictionModel, dataset: DataFrame, costs: list[float] | ThresholdCurve | 주어진 모델 하나의 비용별 임계값 곡선을 만든다. 특징 표를 학습과 같은 분할(ModelEvaluator.split_by_repo)로 나눠 검증셋에 그 모델로 확률을 내고(predict_proba), 비용마다 best_threshold 로 임계값을 구한다. 점의 수치(절감 · 오중단 · 기대 손익)도 검증셋 값이다(measured_on = validation) — 후보끼리 비교해 고르는 데 쓴다. 곡선의 판정 시점은 모델의 판정 시점이다. 운영에 올릴 모델을 고를 때 후보마다 이것으로 곡선을 만들어 같은 비용에서 기대 손익을 비교하고, 고른 모델의 곡선은 measure_on_test 로 수치를 시험셋에서 다시 잰 뒤 운영 곡선으로 쓴다 — 처음 운영과 재학습(SS_UCD_010-07) 모두 같다. 이미 뽑아 둔 특징 표로 되므로 궤적이 필요 없고, 곡선이 그 모델의 확률로 만든 것임이 보장된다 |
| best_threshold | - | probs: list[float], labels: list[int], timepoint: int, cost: float | CurvePoint | 검증셋의 확률과 라벨로, 절감 예상 스텝과 정상 실행 오중단 비용의 기대 손익이 최대인 임계값을 찾는다(SFR.POL.002). 학습셋으로 구하면 곡선이 실제보다 좋게 나온다. 이렇게 고른 임계값의 수치는 고른 자료(검증셋)에서도 좋게 나오므로 최종 수치는 시험셋에서 다시 잰다(measure_on_test) |
| measure_on_test | + | model: PredictionModel, curve: ThresholdCurve, dataset: DataFrame | ThresholdCurve | 고른 모델 · 곡선의 최종 수치를 낸다. 곡선의 임계값은 그대로 두고(검증셋에서 정한 값), 각 임계값을 시험셋에 적용해 절감 · 오중단 · 기대 손익을 다시 계산한 곡선을 돌려준다(measured_on = test). 운영 곡선은 이것이다 — 운영자 화면의 미리보기 수치가 임계값을 고른 자료가 아닌 자료에서 나온 값이 된다. 고르기 전의 후보에는 부르지 않는다 — 시험셋 수치를 보고 고르면 시험셋이 검증셋 노릇을 하게 된다 |
| save | + | curve: ThresholdCurve, path: str | | 곡선 전체와 도출 근거를 기록한다 |
※ SFR.DEC.002(작업 특성별 판정 시점, 도전)는 별도 오퍼레이션을 두지 않는다. 그룹별로 나눈 데이터에 같은 분석을 적용한다. 조건부 시점의 운영 적용은 그룹 간 차이가 확인된 뒤 설계한다(SS_UCD_010-06).

### SS_DC_010-06 ThresholdCurve
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| timepoint | + | int | | 곡선을 만든 모델의 판정 시점 — analyze 가 만든 곡선은 권장 시점(운영 모델은 이 시점으로 학습한다), curve_for 가 만든 곡선은 넘겨받은 모델의 시점. 모델과 짝인지 확인할 때 이 값을 모델의 판정 시점과 맞춰 본다(DecisionEngine.set_model) |
| points | + | list[CurvePoint] | [] | 오중단 비용별 임계값 곡선 |
| measured_on | + | str | "validation" | 점의 수치(절감 · 오중단 · 기대 손익)를 잰 묶음 — validation(curve_for · analyze 가 만든 선택용 곡선) · test(measure_on_test 가 다시 잰 운영 곡선). 임계값은 어느 쪽이든 검증셋에서 정한 값이다 |
| timepoint_curve | + | list[tuple[int, float, float]] | [] | 시점별(판정 시점, AUC, 예상 절감 스텝) — 시점 선택의 근거(검증셋 값). curve_for 로 만든 곡선은 시점을 탐색하지 않아 비어 있다 |
| rationale | + | str | "" | 권장 조합의 도출 근거 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| threshold_for | + | cost: float | CurvePoint | 오중단 비용에 대응하는 점을 곡선에서 읽는다 — 다시 계산하지 않는다 |

### SS_DC_010-07 DatasetUpdater
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| min_samples | + | int | | 재학습에 필요한 최소 신규 건수(대안 가). 값은 운영 데이터를 본 뒤 정한다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| update | + | since: datetime | UpdateReport | since 이후 종료 기록된(RunRecord.ended_at) 운영 실행으로 학습 데이터를 갱신하고 재학습 · 비교 평가를 돌린다. 지금의 운영 모델과 곡선은 DecisionEngine.operating_pair 로 받는다 — 운영 모델은 비교 대상이고, 신규 실행의 특징은 그 모델의 판정 시점 · 관측 구간으로 뽑으며(기존 학습 데이터와 같은 조건이어야 합칠 수 있다), 새 곡선은 운영 곡선과 같은 비용 목록으로 만든다. 비교는 같은 분할의 검증셋에서 한다 — AUC 는 기록하고(ModelEvaluator.compare), 반영 판단은 새 모델과 이전 모델 각자의 곡선(DecisionCriteriaAnalyzer.curve_for, 합친 특징 표)에서 지금 정책의 비용으로 읽은 기대 손익(CurvePoint.expected_gain)으로 한다. 새 모델이 이전 이상이면 그 곡선의 수치를 시험셋에서 다시 재(measure_on_test) 한 쌍으로 반영하고(DecisionEngine.set_model) 시험셋 AUC 를 최종 수치로 기록한다(evaluate, subset = test). 낮으면 이전 모델을 유지한다(SFR.MGT.002). 시험셋 수치는 반영 판단에 쓰지 않는다. 비교 기준은 현재 정책 비용에서의 기대 손익이고 AUC 는 함께 기록한다(SFR.MGT.002 · SWFR.MGT.002, 요구사항 1.3 이 이 결정에 문구를 맞췄다) |
| select_labeled | - | records: list[RunRecord] | list[RunRecord] | 반복 한도 도달 여부가 확인된 실행만 고른다 — 중단된 실행은 결과가 관측되지 않아 빠진다. 미개입 표본 여부와 비율을 함께 센다(SFR.MGT.001) |
| merge | - | table: DataFrame | DataFrame | 검증을 통과한 신규 실행을 기존 학습 데이터에 더하고, 갱신된 데이터셋과 구성 내역(신규 건수 · 미개입 표본 비율)을 저장한다 |

### SS_DC_010-08 CurvePoint
| 속성 | 타입 | 설명 |
|---|---|---|
| cost | float | 정상 실행 오중단 비용(또는 상대 비용) |
| threshold | float | 기대 손익이 최대인 중단 임계값 — 검증셋에서 정한다 |
| saved_steps | float | 예상 절감 스텝 — 곡선의 measured_on 묶음에서 잰 값(선택용 곡선은 검증셋, 운영 곡선은 시험셋) |
| false_stops | int | 평가 데이터에서의 정상 실행 오중단 수(SFR.UI.002) — 운영 곡선에서는 시험셋 값 |
| expected_gain | float | 이 임계값에서의 기대 손익 — 절감 예상 스텝과 오중단 비용으로 계산해 best_threshold 가 검증셋에서 최대로 만든 값(SFR.POL.002). 선택용 곡선에서 같은 비용의 모델끼리 비교하는 기준이다. 운영 곡선에서는 같은 임계값을 시험셋에 적용한 값이다 |

### SS_DC_010-09 LoadReport
| 속성 | 타입 | 설명 |
|---|---|---|
| processed | int | 처리 건수 |
| failed | int | 실패 건수 |
| failures | list[tuple[str, str]] | 실패 목록(궤적 ID, 사유) — 적재 종료 후 보고한다 |

### SS_DC_010-10 ValidationReport
| 속성 | 타입 | 설명 |
|---|---|---|
| total | int | 검사 건수 |
| passed | int | 통과 건수 — 이후 모든 수치의 분모 |
| excluded | dict[str, int] | 사유별 제외 건수 |

### SS_DC_010-11 EvaluationReport
| 속성 | 타입 | 설명 |
|---|---|---|
| model_type | str | 평가한 모델 종류 |
| timepoint | int | 측정 조건 — 기준 시점(창 크기). 평가한 모델의 학습 조건과 같다 |
| window | int \| None | 측정 조건 — 관측 구간 |
| features | list[str] | 측정 조건 — 특징 정의(이름 · 순서) |
| data_version | str | 평가한 모델의 학습 데이터 버전 — 모델 종류 · 기준 시점 · 관측 구간과 함께 어느 모델의 수치인지 가린다 |
| population | dict | 모집단 — 측정한 묶음(검증셋 또는 시험셋)의 건수 · 양성 건수, 판정 시점 전에 끝나 빠진 건수 |
| auc | float \| None | 측정한 묶음의 AUC. 검사에 실패하면 기록하지 않는다(None) |
| split | dict | 분할 조건 — 저장소 단위, 세 묶음(학습 · 검증 · 시험)의 비율 · 시드, 측정한 묶음(validation · test) |
| checks | dict[str, bool] | 누수 검사 · 특징 일치 검사 결과 |
| failed_items | list[str] | 어긋난 항목 |
| feature_stats | dict | 학습 데이터의 특징 분포 |
※ AUC 는 창 크기 · 분할 방식 · 특징 정의 · 모집단에 따라 달라지므로 값과 측정 조건을 반드시 함께 남긴다. 재학습 비교는 같은 분할에서 해야 하는데(SWFR.MGT.002), 조건 없이 값만 남으면 두 수치가 같은 조건인지 확인할 수 없다. 검증셋 수치(고르는 과정)와 시험셋 수치(최종)도 측정한 묶음을 적어 구분한다.

### SS_DC_010-12 UpdateReport
| 속성 | 타입 | 설명 |
|---|---|---|
| new_count | int | 추가된 신규 건수 |
| holdout_ratio | float | 신규 건 중 미개입 표본 비율(SFR.MGT.001) |
| applied | bool | 새 모델을 운영에 반영했는지. 반영하면 그 모델의 시험셋 수치가 운영 곡선(measure_on_test)과 시험셋 평가 보고서로 남는다 |
| comparison | list[EvaluationReport] | 새 모델과 이전 모델의 검증셋 AUC 비교 결과(기록) |
| gain_comparison | list[CurvePoint] | 새 모델과 이전 모델 각자의 곡선에서 정책 비용으로 읽은 점(임계값 · 절감 · 오중단 · 기대 손익, 검증셋 값) — 반영 판단의 근거(SFR.MGT.002 "비교 결과를 기록") |
| reason | str | 미반영 · 미수행 사유(데이터 부족, 정책 비용에서 기대 손익 하락) |

### SS_DC_020-01 AgentMonitor
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| sessions | - | dict[str, MonitorSession] | {} | 감시 중인 세션 |
| idle_timeout | + | int | 300 | 휴면 전환 대기 시간(초). 5분은 초기값이며 실측 후 조정한다(SFR.MON.002) |
| unclassified_limit | + | float | | 미분류 비율 한계 — 넘으면 판정 불가로 마감한다(QUR.INT.001). 값은 실측 후 정한다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| on_start | + | session_id: str, step_limit: int, repo: str | | 감시 세션을 연다. 스텝 한도와 작업 대상 저장소는 하네스가 실행 정보에서 준다(받는 방식은 인터페이스 설계서) — 둘 다 종료 때 궤적에 옮겨 적혀 재학습의 라벨 · 저장소 단위 분리 기준이 된다. 세션을 열면서 판정 엔진이 그때의 운영 모델 · 곡선을 세션에 묶게 한다(DecisionEngine.bind) |
| on_step | + | session_id: str, step: Step | | 중복 스텝과 마감된 세션의 스텝은 다시 집계하지 않는다. 휴면 세션이면 누적 상태를 그대로 두고 감시 중으로 되돌린다(SS_UCD_020-01 대안 다). 새 스텝이면 세션의 추출기(MonitorSession.extractor)로 특징을 누적하고 처리 시간을 잰다. 미분류 비율이 한계를 넘으면 판정 불가로 마감하고, 세션 모델의 판정 시점(session.model.timepoint)에 닿았고 아직 판정하지 않았으면(decided) 판정을 호출한다 |
| on_end | + | session_id: str, exit_status: str | | 세션을 마감하고 최종 상태를 기록한다. 판정 시점 전에 끝났으면 마감 사유를 '판정 시점 미도달'로 남긴다. 이미 마감된 세션(중단 · 중단 실패 · 판정 불가)은 마감 사유를 바꾸지 않고 종료 상태만 기록한다. 대체 종료를 걸어 둔 세션(stop_pending)이면 여기서 중단 결과를 정한다 — 종료 상태가 '중단됨'(붙잡은 행동을 거절하고 닫음)이면 record_stop(natural_end=False) · 마감 사유 '중단', 아니면 붙잡기 전에 스스로 끝난 것이라 record_stop(natural_end=True, 절감 0) · '실행 종료'(SS_UCD_020-03 대안 가 · 나) |
| sweep_idle | + | now: datetime | | 마지막 수신 후 idle_timeout 이 지난 세션을 휴면으로 바꾼다. 누적 상태는 유지한다. 스텝이 '오지 않는' 것을 감지하는 일이라 스텝 수신을 계기로 부를 수 없고 주기적으로 불러야 한다 — 부르는 주체와 주기는 아키텍처 설계서에서 정한다 |

### SS_DC_020-02 MonitorSession
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| session_id | + | str | | 감시 세션 식별자(하네스 제공) |
| state | + | str | "active" | 감시 중(active) · 휴면(dormant) · 마감(closed) |
| close_reason | + | str \| None | None | 마감 사유 — 실행 종료 · 판정 불가 · 판정 시점 미도달 · 중단 · 중단 실패. 에이전트 종료 상태와는 다른 축이다 |
| step_limit | + | int | | 에이전트의 반복 한도 — 절감 스텝 계산에 쓴다. 실행 시작 시 하네스에서 받는다. 종료 기록 때 궤적에도 옮겨 적는다(Trajectory.step_limit — 재학습 라벨의 기준) |
| repo | + | str | | 작업 대상 저장소 — 실행 시작 시 하네스에서 받는다. 종료 기록 때 궤적에 옮겨 적는다(Trajectory.repo — 재학습의 저장소 단위 분리 기준, SFR.EVL.001) |
| model | + | PredictionModel | | 세션을 열 때의 운영 모델(DecisionEngine.bind). 도중에 운영 모델이 바뀌어도 이 세션은 끝까지 이 모델로 판정한다 — 누적한 특징값은 이 모델의 판정 시점 · 관측 구간으로 쌓은 것이다 |
| curve | + | ThresholdCurve | | model 과 짝인 임계값 곡선. 임계값은 판정할 때 이 곡선에서 그때의 정책 비용으로 읽는다 — 운영자가 비용을 바꾸면(SS_UCD_030-01) 진행 중인 세션에도 반영되고, 모델이 바뀌어도 이 세션의 곡선은 그대로다 |
| extractor | + | FeatureExtractor | | model 의 학습 조건(판정 시점 · 관측 구간)으로 만든 추출기 — 학습과 같은 정의(공통 클래스)를 쓴다 |
| steps | - | list[Step] | [] | 수신한 스텝 — 종료 시 궤적으로 저장한다 |
| feature_state | + | FeatureState | 빈 상태 | 누적 특징 상태 — 휴면 중에도 유지한다 |
| last_step_at | + | datetime \| None | None | 마지막 스텝 수신 시각 — 휴면 판단 |
| latencies | + | list[float] | [] | 스텝별 처리 시간(ms) — 수신부터 처리 완료까지. 판정 시점의 스텝은 판정까지 포함한다(SPR.MON.001 "스텝 수신부터 중단 여부 판정까지") |
| decided | + | bool | False | 판정 수행 여부 — 세션당 최대 1회 |
| stop_pending | + | bool | False | 대체 종료를 걸고 종료 사건을 기다리는 중. 차단 설정이 걸렸을 뿐 실행은 아직 끝나지 않았으므로 기록 · 마감하지 않는다 — 중단인지 자연 종료인지는 on_end 가 종료 상태로 정한다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| add_step | + | step: Step | bool | 같은 스텝 식별자(step_id)가 없으면 추가하고 True, 이미 있으면 False(중복 수신, SS_UCD_020-01 대안 나) |
| record_latency | + | ms: float | | 스텝 처리 시간을 기록한다 |
| close | + | reason: str | | 세션을 마감하고 사유를 남긴다 |

### SS_DC_020-03 DecisionEngine
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| model | - | PredictionModel | | 운영 모델 — 새로 여는 세션에 묶는다. 진행 중인 세션은 자기가 묶은 모델(MonitorSession.model)을 쓴다 |
| curve | - | ThresholdCurve | | 운영 모델과 짝인 임계값 곡선 — model 과 함께 새 세션에 묶는다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| decide | + | session: MonitorSession | Decision | 세션이 묶은 모델 · 곡선으로 판정한다. 세션의 추출기로 특징을 산출하고, 세션 모델로 예측하고, 세션 곡선에서 현재 정책의 비용으로 읽은 임계값과 비교해 STOP · CONTINUE 를 정한다(SFR.POL.001). STOP 이면 미개입 표본인지 정하고, 판정을 기록한 뒤 미개입이 아닌 STOP 만 실행 중단을 호출한다. 미개입 STOP 은 통보만 한다. 판정을 마치면 세션의 decided 를 True 로 둔다(세션당 1회) |
| draw_holdout | - | ratio: float | bool | 설정된 미개입 비율에 따라 표본 여부를 무작위로 정한다(SFR.POL.003) |
| operating_pair | + | | tuple[PredictionModel, ThresholdCurve] | 지금의 운영 모델과 곡선을 돌려준다. 재학습(SS_UCD_010-07)이 여기서 이전 모델(비교 대상), 신규 실행의 특징 추출 조건(모델의 판정 시점 · 관측 구간), 새 곡선의 비용 목록(곡선의 비용들)을 얻는다 |
| bind | + | session: MonitorSession | | 세션을 열 때 지금의 운영 모델과 곡선을 세션에 묶고, 그 모델의 학습 조건(판정 시점 · 관측 구간)으로 세션의 추출기를 만든다. 이후 운영 모델이 바뀌어도 이 세션은 묶은 쌍으로 끝난다 |
| set_model | + | model: PredictionModel, curve: ThresholdCurve | bool | 운영 모델과 그 곡선을 한 쌍으로 바꾼다 — 처음 운영을 시작할 때와 재학습(SS_UCD_010-07)에서 새 모델이 이전 이상일 때 부른다. 곡선은 그 모델로 만든 것을 넘긴다 — 처음 운영과 재학습 모두 DecisionCriteriaAnalyzer.curve_for 로 만들고, 고른 뒤 measure_on_test 로 수치를 시험셋에서 다시 잰 것이다. analyze 가 돌려준 곡선은 analyze 안에서 기본 모델(로지스틱 회귀)로 학습한 모델의 것이라, 비교 끝에 다른 모델을 운영하면 맞지 않는다. 처음 운영할 모델은 후보마다 curve_for 로 곡선을 만들어 비용 범위 전체를 나란히 보고 분석 담당자가 고른다(아직 정책 비용이 없다). 첫 운영은 판정 기준 도출(SS_UCD_010-06)의 마지막 단계에서 분석 담당자가 고른 모델로 부른다. 곡선의 판정 시점(curve.timepoint)이 모델의 판정 시점과 다르면 바꾸지 않고 False 를 돌려준다 — 다른 시점 모델의 확률에 그 곡선의 임계값을 걸면 의미가 없다. 바꾸면 운영자 화면도 새 곡선을 쓰도록 PolicyManager.load_curve 를 부른다. 바뀐 쌍은 이후에 여는 세션부터 쓰고, 진행 중인 세션은 bind 때 받은 쌍으로 끝낸다. 자동으로 반영할지 사람이 승인한 뒤 부를지는 아키텍처 설계서에서 정한다 |

### SS_DC_020-04 Decision
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| session_id | + | str | | 판정한 감시 세션 |
| result | + | str | | STOP · CONTINUE — 확률이 임계값 이상이면 STOP |
| probability | + | float | | 예측 확률 0~1 |
| threshold | + | float | | 판정에 쓴 중단 임계값 — 세션이 묶은 곡선에서 판정 당시의 비용으로 읽은 값 |
| timepoint | + | int | | 판정 시점(스텝 수) |
| top_contributions | + | list[tuple[str, float]] | [] | 기여 특징 상위 2~3개 — 판정 근거 |
| is_holdout | + | bool | False | 미개입 표본 여부. STOP 이면서 True 면 중단하지 않고 끝까지 관측한다 |
| model_version | + | str | | 판정에 쓴 모델의 판 이름 — 세션이 묶은 모델(MonitorSession.model.version). 운영 모델이 바뀐 뒤에도 과거 판정이 어느 모델의 것인지 가린다 |
| holdout_ratio | + | float | | 판정 당시 정책의 미개입 비율 — 표본 여부와 함께 기록해야 재학습이 편향을 보정할 수 있다(SFR.MGT.001, SS_UCD_020-04 기본 4) |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| reason | + | | str | 중단 사유 문자열 — 예측 확률 · 임계값 · 판정 시점(SFR.INT.001) |

### SS_DC_020-05 ExecutionController
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| stop | + | session: MonitorSession, decision: Decision | bool | 정상 중단 신호를 중단 사유와 함께 보낸다(SFR.INT.001). 실패하면 대체 종료 수단을 쓰고, 그래도 안 되면 상태 · 원인을 기록하고 운영자에게 통보한다(QUR.INT.001). 자연 종료가 먼저 적용됐으면 절감 0으로 기록한다. 정상 중단했거나 중단에 실패하면 세션을 그 사유로 바로 마감하고(MonitorSession.close), 정상 중단했으면 종료 기록(HistoryManager.record_end, 종료 상태 '중단됨')도 남긴다. 대체 종료는 차단 설정이 걸렸을 뿐 실행이 끝난 것이 아니라서 세션에 stop_pending 만 두고 기록 · 마감은 종료 사건(AgentMonitor.on_end)에 맡긴다. 반환은 정상 중단했거나 차단 설정을 걸었으면 True — 중단된 실행은 하네스가 종료 사건을 보내지 않을 수 있다(docs/17 PoC: pause 로 멈춘 실행은 '일시정지'로 남았다). 중단에 실패한 실행은 계속 돌다 끝나므로 종료 기록은 on_end 가 남긴다 |

### SS_DC_020-06 HarnessAdapter
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| subscribe | + | monitor: AgentMonitor | | 실행 시작 · 스텝 · 종료 사건을 감시자에게 전달한다(SIR.INT.001) 종료 사건에는 종료 상태가 담긴다(SWIR.INT.001, 요구사항 1.2) |
| send_stop | + | session_id: str, reason: str | str | 프레임워크가 정의한 정상 중단 신호를 사유와 함께 보낸다. 결과는 중단됨 · 이미 종료 · 실패 |
| force_stop | + | session_id: str | bool | 대체 종료 수단. 방식과 작업 공간 부작용은 인터페이스 설계서에서 정한다. True 는 다음 행동을 붙잡는 설정이 걸렸다는 뜻이고 종료 확인이 아니다 — 붙잡아 거절하고 대화를 닫으면 종료 사건을 종료 상태 '중단됨'으로, 그 전에 에이전트가 스스로 끝나면 그 종료 상태로 넘긴다 |
※ 인터페이스다. OpenHands 연동 구현체는 연동 PoC(WBS 5.1.1) 뒤 아키텍처 설계서에서 정한다.

### SS_DC_020-07 HistoryManager
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| records | - | dict[str, RunRecord] | {} | 실행별 이력. 저장은 SQLite(실행 기록 검색)와 JSONL(긴 궤적)로 정했다(계획서 IS-03, 2026.10.31). 표 구성은 아키텍처 설계서와 인터페이스 설계서(이력 데이터 설계)에서 정한다 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| record_decision | + | decision: Decision | | 판정 결과와 근거(확률 · 임계값 · 판정 시점 · 기여 특징), 판정에 쓴 모델의 판 이름(Decision.model_version), 미개입 표본 여부와 비율(Decision.is_holdout · holdout_ratio)을 기록한다(SFR.LOG.001) 판정이 난 그 시점에 기록한다(SWFR.LOG.003, 요구사항 1.2) |
| record_stop | + | session: MonitorSession, natural_end: bool | | 중단 시각 · 중단 시점 스텝 수와 예상 미사용 스텝(한도 − 중단 시점)으로 절감 효과를 기록한다(SFR.LOG.002). 자연 종료가 먼저면 절감 0으로 적고 중단 여부는 False 로 둔다 — 최종 결과가 관측됐으므로 학습 대상에 포함된다(SS_UCD_020-03 대안 나) 중단 처리 시점에 기록한다(SWFR.LOG.003) |
| record_stop_failure | + | session: MonitorSession, cause: str | | 중단 실패 상태와 원인(RunRecord.stop_failure_cause)을 기록하고 비정상 종료로 표시한다(마감 사유 '중단 실패') — 학습 대상에서 빠진다 중단 처리 시점에 기록한다(SWFR.LOG.003) |
| record_end | + | session: MonitorSession, exit_status: str | | 종료 상태와 마감 사유를 기록하고, 수신 스텝을 공통 스키마 궤적으로 저장한다(초기 구현은 로컬 저장). 세션의 스텝 한도와 작업 대상 저장소도 궤적에 함께 적는다 — 한도가 다른 실행을 재학습에서 가려내고(Trajectory.label), 합친 데이터를 저장소 단위로 나누는(SFR.EVL.001) 근거다. 기록 시각을 ended_at 에 남긴다. 저장 전에 적재와 같은 규칙(TrajectoryManager.mask_secrets)으로 인증정보 · 민감정보를 지운다 — 명령 인자에 토큰 등이 들어올 수 있다(QUR.SEC.001). 실행 종료(AgentMonitor.on_end — 대체 종료한 실행도 여기)와 정상 중단(ExecutionController, 종료 상태 '중단됨') 때 부른다. 같은 세션에 다시 부르면 종료 상태와 궤적만 고친다 — 마감 사유는 바꾸지 않는다 종료 사건을 받은 시점에, 중단된 실행은 종료 사건이 오지 않을 수 있어 중단 처리 때 기록한다(SWFR.LOG.003) |
| list_runs | + | filter: dict | list[RunRecord] | 조건에 맞는 실행 목록을 돌려준다 |
| run_detail | + | run_id: str | RunRecord | 실행 하나의 판정 이력과 근거를 돌려준다 |
| load_trajectory | + | run_id: str | Trajectory | 운영 중 저장한 궤적을 돌려준다 — 재학습 입력 |
| stats | + | | dict[str, float] | 전체 실행 수 · 중단 실행 수 · 절감 스텝. 절감 스텝은 추정값으로 표시한다(SFR.UI.002) |

### SS_DC_020-08 RunRecord
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| run_id | + | str | | 실행 식별자(감시 세션 ID) |
| step_count | + | int | 0 | 실행 스텝 수 |
| probability | + | float \| None | None | 예측 확률. 판정 없이 마감되면 비운다 |
| threshold | + | float \| None | None | 판정에 쓴 중단 임계값 |
| timepoint | + | int \| None | None | 판정 시점. 판정 없이 마감되면 비운다 |
| model_version | + | str \| None | None | 판정에 쓴 모델의 판 이름(Decision.model_version). 판정 없이 마감되면 비운다 — 운영 모델이 바뀐 뒤에도 과거 판정이 어느 모델 · 사상표의 것인지 가린다(판이 사상표 사본을 담는다) |
| top_contributions | + | list[tuple[str, float]] | [] | 기여 특징 상위 2~3개 — 판정 근거 |
| result | + | str \| None | None | 판정 결과 STOP · CONTINUE |
| stopped | + | bool | False | 중단 여부 |
| stopped_at | + | datetime \| None | None | 중단 시각 |
| saved_steps | + | int | 0 | 절감 스텝 — 중단하지 않았으면 한도까지 갔으리라는 전제의 추정값 |
| exit_status | + | str \| None | None | 에이전트 종료 상태. 중단한 실행은 '중단됨'으로 먼저 적고, 나중에 종료 사건이 오면 그 값으로 고친다 |
| ended_at | + | datetime \| None | None | 종료 기록 시각(record_end) — 재학습이 since 이후 실행을 고르는 기준(DatasetUpdater.update) |
| close_reason | + | str \| None | None | 감시 세션 마감 사유. 중단 실패는 '중단 실패'로 남아 비정상 종료로 읽힌다(label_available). 요구사항 · 유스케이스 명세서의 "종료 사유"가 이 값이다(요구사항정의서 1.4 용어 정리) |
| stop_failure_cause | + | str \| None | None | 중단 실패 원인(record_stop_failure, QUR.INT.001 "상태와 원인을 기록") |
| is_holdout | + | bool | False | 미개입 표본 여부 |
| holdout_ratio | + | float \| None | None | 판정 당시의 미개입 비율(선택 비율) |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| label_available | + | | bool | 반복 한도 도달 여부를 알 수 있는지. 중단된 실행 · 판정 불가 · 비정상 종료는 False |
※ 저장 항목은 SFR.LOG.001 · SFR.LOG.002 와 SS_UCD_020-04 기본 2~4를 따른다. 재학습(SS_UCD_010-07)과 조회(SS_UCD_030-02 · 030-03)가 이 기록을 읽는다.

### SS_DC_030-01 PolicyManager
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| curve | - | ThresholdCurve | | 운영 곡선 — 판정 기준 도출(SS_UCD_010-06)이 만든 것으로, 정책 화면의 미리보기 · 적용이 읽는다. 운영 모델이 바뀔 때 DecisionEngine.set_model 이 load_curve 로 함께 바꾼다 |
| policy | - | StopPolicy | | 적용 중인 정책 |

| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| preview | + | cost: float | CurvePoint | 비용에 대응하는 임계값 · 예상 절감 · 예상 오중단을 곡선에서 읽는다. 임계값을 직접 계산하지 않는다. 운영 곡선의 수치는 시험셋 값이다(ThresholdCurve.measured_on) |
| apply | + | cost: float, holdout_ratio: float | | 곡선에서 비용에 대응하는 임계값을 읽어 정책(StopPolicy)을 만들고 저장한다. 이후 판정에 반영한다 |
| current_policy | + | | StopPolicy | 적용 중인 정책을 돌려준다 — 판정(SS_UCD_020-02)이 읽는다 |
| load_curve | + | curve: ThresholdCurve | | 판정 기준 도출이 만든 곡선을 넣는다 — 운영 모델과 곡선을 한 쌍으로 바꾸는 DecisionEngine.set_model 이 부른다(처음 운영 SS_UCD_010-06, 재학습 SS_UCD_010-07). 곡선은 특정 모델의 확률로 만든 것이라 모델과 함께 바뀐다. 적용 중인 정책이 있으면 그 비용으로 새 곡선에서 임계값을 다시 읽어 정책을 고친다 |

### SS_DC_030-02 StopPolicy
| 속성 | 가시성 | 타입 | 기본값 | 설명 |
|---|---|---|---|---|
| false_stop_cost | + | float | | 정상 실행 오중단 비용 또는 상대 비용(SFR.POL.003) |
| threshold | + | float | | 비용에 대응해 운영 곡선에서 읽은 중단 임계값 — 운영자 화면에 보이는 값이고, 새로 여는 세션의 판정값과 같다. 판정은 세션이 묶은 곡선에서 다시 읽으므로, 도중에 모델이 바뀐 세션은 옛 곡선의 값으로 판정한다 |
| holdout_ratio | + | float | 1.0 | 미개입 비율 0~1. 1이면 권고 전용 모드(중단 없이 통보만). 도입 초기값이다 |
※ 도입 초기에 미개입 비율 100%(권고 전용 모드)로 운영한다는 SS_UCD_020-03 구현 시 고려 사항을 기본값으로 삼았다.

### SS_DC_030-03 OperationDashboard
| 오퍼레이션 | 가시성 | 파라미터 | 반환 | 설명 |
|---|---|---|---|---|
| open_policy | + | | | 정책 설정 화면을 연다 |
| preview_policy | + | cost: float | CurvePoint | 입력한 비용의 임계값 · 예상 절감 · 예상 오중단을 보여 준다. 미개입 비율을 0으로 둘 때의 트레이드오프도 함께 보인다 |
| apply_policy | + | cost: float, holdout_ratio: float | | 운영자가 적용을 고르면 정책을 저장한다 |
| show_runs | + | filter: dict | list[RunRecord] | 실행별 상태 · 예측 확률 · 중단 여부 · 종료 상태 · 종료 사유(마감 사유) 목록(SFR.UI.001). 상태는 판정 결과 · 중단 여부 · 마감 사유로 보인다 — 실행 기록은 판정이나 종료 때 생기므로 판정 전 실행은 목록에 없다(요구사항이 판정 전 표시를 요구하지 않는다. SS_UCD_020-01 의 "어떤 실행이 감시 중인지"도 판정 이후 · 종료 이후 목록으로 충족한다고 본다) |
| show_run | + | run_id: str | RunRecord | 판정 이력과 근거(기여 특징 상위 2~3개)를 보여 준다. 판정이 없으면 마감 사유를 보여 준다 |
| show_stats | + | eval_data: bool = False | dict[str, float] | 전체 실행 수 · 중단 실행 수 · 절감 스텝. 평가 데이터 대상이면 정상 실행 오중단 수를 더한다(SFR.UI.002) |
| notify | + | message: str | | 운영자에게 알린다 — 미개입 STOP 판정(SFR.POL.003), 중단 실패(QUR.INT.001) |
※ 화면은 Streamlit(Python)으로 구현한다(계획서 IS-01, 2026.10.31 확정). Streamlit 화면은 다른 컴포넌트가 직접 부를 수 없으므로 notify 는 판정 엔진이 이력 저장소에 남긴 알림을 화면이 다시 그려질 때 읽는 방식이 유력하다 — 확정은 아키텍처 설계서. 예측 확률의 표시 형식은 사용자 인터페이스 설계서에서 정한다.
