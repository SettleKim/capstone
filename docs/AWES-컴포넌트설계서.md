# 컴포넌트 설계서 — 초안 0.2

> 10주차 산출물(11/07 마감) 초안. 양식은 CBD 가이드 2.3절(`templates/_CBD_가이드_추출.txt`,
> `templates/컴포넌트설계서 설명과 예시.hwp` 와 같다).
> 근거는 클래스 설계서 1.0(`docs/AWES-클래스설계서.md` — 클래스 31개, 시퀀스도 14장의 호출 관계),
> 프로젝트 계획서 2.3.5 주요 컴포넌트(8개), 유스케이스 명세서의 전제조건·종료조건, 요구사항정의서 1.2 이다.
> 0.2 부터 앞 산출물은 **편집본**(`docs/AWES-유스케이스명세서.docx` · `docs/AWES-사용자인터페이스설계서.docx` · `docs/AWES-요구사항정의서.xlsx`)을 근거로 한다.
> 0.1 은 유스케이스를 9/19 비교용 초안(html), UI 를 비교용 초안(`_비교초안.md`)으로 읽어 UI 결정 1 · 4 · 6 을 인용했는데, 셋 다 편집본에 없거나 달랐다.
> `>` 줄은 md 에만 남는 메모다. 구조도는 mermaid 로 그렸고 제출본에서 다시 그린다.

## 0. 결정 사항

> 2026.10.31 김세준 확정(10건 모두 제안대로). 바꾸려면 이유 칸의 근거가 왜 더는 맞지 않는지를 같이 적는다.

| # | 항목 | 결정 | 이유 |
|---|---|---|---|
| 1 | 컴포넌트 구성 | 계획서 2.3.5 의 8개에 **Model Analyzer · Harness Adapter 를 더한 10개** | 계획서 8개에는 학습 · 평가 · 판정 기준 도출 · 재학습 클래스(`ModelTrainer` · `ModelEvaluator` · `DecisionCriteriaAnalyzer` · `DatasetUpdater`)가 들어갈 곳이 없다. 계획서의 Prediction Model 은 "확률로 예측한다"뿐이다. 하네스 연동(`HarnessAdapter`)은 수신(Agent Monitor 쪽)과 중단 신호(Execution Controller 쪽)를 함께 맡아 둘 중 어느 한쪽에 넣으면 다른 쪽이 그 컴포넌트에 기대게 된다. 계획서 8개의 이름은 그대로 둔다(팀 합의 — 이름을 바꾸면 앞 문서를 다 고쳐야 한다) |
| 2 | 묶는 기준(C&V) | **함께 바뀌는 것끼리 묶고, 엔티티는 그것을 만들고 지키는 컴포넌트에 둔다** | 양식 작성 목적의 "공통성과 변경성" 기준. 아래 3~5 가 이 기준을 적용한 자리다 |
| 3 | Prediction Model 과 Model Analyzer 를 나눔 | Prediction Model = 모델 · 예측 · 임계값 곡선. Model Analyzer = 학습 · 평가 · 기준 도출 · 재학습 | 온라인 판정이 쓰는 것은 `predict` · `threshold_for` 뿐이고 이 둘은 거의 바뀌지 않는다. 학습 · 평가 쪽은 실험 설계가 바뀔 때마다 바뀐다. 합치면 온라인 감시가 오프라인 실험 코드까지 끌고 다닌다. 또 `DatasetUpdater` 가 Decision Engine 을 부르고 Decision Engine 은 모델을 쓰므로, 합치면 두 컴포넌트가 서로 부르게 된다 |
| 4 | 임계값 곡선의 자리 | `ThresholdCurve` · `CurvePoint` 는 **Prediction Model** | 곡선은 특정 모델의 확률로 만든 것이라 모델과 한 쌍으로 다닌다(클래스 설계서 `set_model`). 만드는 곳(Model Analyzer)에 두면 Decision Engine 과 정책이 곡선을 읽으려고 Model Analyzer 에 기대고, Model Analyzer 도 Decision Engine 을 부르므로 서로 부르게 된다 |
| 5 | 중단 정책의 자리 | `PolicyManager` · `StopPolicy` 는 **Decision Engine** | 정책(비용 → 임계값, 미개입 비율)은 판정 규칙이라 SFR.POL 요구가 바뀌면 판정과 함께 바뀐다. 화면은 Streamlit 으로 정했는데(계획서 IS-01, WBS 5.1.3 — 2026.10.31 임희수 선정 · 팀 확정), Streamlit 은 사용자 조작마다 화면 스크립트를 처음부터 다시 실행하므로 정책 논리를 화면에 두면 화면 코드와 함께 다시 돌고 함께 흔들린다. (기술 선정 전의 근거는 "화면 기술은 아직 정하지 않았으므로"였다 — 기술이 정해져도 결정은 그대로 성립한다.) 모델 · 곡선 교체(`set_model` → `load_curve`)가 한 컴포넌트 안에서 끝나 쌍이 어긋날 틈이 없다 |
| 6 | ID 체계 | 컴포넌트 `SS_CO_010` ~ `SS_CO_100`(10 단위), 인터페이스 `SS_IC_<컴포넌트 번호>`, 내부 클래스는 **클래스 설계서 ID 그대로** | 작성 사례 체계(`SS_CO_010` · `SS_IC_030`). 양식 항목 설명이 "내부 클래스 ID 는 설계 클래스 ID 와 일관성을 가져야 한다"고 정했다. 컴포넌트가 서브시스템을 넘나들어(Feature Extractor 는 분석 · 감시 둘 다) 클래스 ID 처럼 서브시스템 번호를 붙일 수 없다 |
| 7 | 구조도 단위 | **서브시스템(유스케이스 다이어그램)별 3장** — `SS_UCD_010` · `020` · `030` | 양식은 "유스케이스별로 작성"인데, 작성 사례는 한 장에 관련 유스케이스 ID 하나(`SS_UC_010`)를 단다. 유스케이스 14건마다 그리면 한 장에 컴포넌트가 2~6개라 같은 화살표가 되풀이된다. 클래스도는 14장으로 그렸지만 그쪽은 장마다 펼치는 속성 · 오퍼레이션이 달랐다 |
| 8 | 인터페이스 범위 | 컴포넌트마다 인터페이스 하나. Serviced 는 **다른 컴포넌트나 액터가 부르는 오퍼레이션만**, Required 는 다른 컴포넌트에서 부르는 것 | 컴포넌트 안에서만 부르는 것(`split_by_repo` · `load_curve` · `best_threshold` 등)까지 올리면 인터페이스가 클래스 정의의 복사본이 된다. 다른 컴포넌트가 직접 부르는 엔티티 오퍼레이션(`MonitorSession.close` · `Decision.reason` 등)은 올린다 — 실제로 경계를 넘는 호출이다 |
| 9 | 요구사항 ID | 컴포넌트 개요에 **구현 요구사항**을 적는다. 시스템 요구사항 33건을 모두 한 곳 이상에 배정 | 팀 합의(`docs/03_팀합의사항.md` — "11.07 컴포넌트 설계서: 이 컴포넌트가 SFR.xxx 를 구현한다"). 양식에 칸은 없지만 15주차 추적서가 요구사항 → 유스케이스 → 클래스 → 컴포넌트로 잇는다 |
| 10 | 서로 부르는 컴포넌트 쌍 | 그대로 두고 **1장 비고에 적는다**. 끊는 방식은 아키텍처 설계서에서 정한다 | 세 쌍이 남는다(1장 ※). 모두 클래스 설계서 1.0 의 흐름 — 세션 · 판정 객체를 인자로 넘기는 것과 화면 통보 — 에서 나온다. 여기서 끊으면 제출한 클래스 설계서의 오퍼레이션이 바뀐다 |

---

## 제·개정 이력

| 날짜 | 버전 | 작성자 | 승인자 | 내용 |
|---|---|---|---|---|
| 2026.10.31 | 0.1 | 김세준 | | 초안 |
| 2026.10.31 | 0.2 | 김세준 | | 1차 검토 반영(서로 부르는 쌍 정정 — DE ↔ EC 추가 · AM ↔ HA 철회, 요구사항 겹침 5건, 계획서 문장 서술), 편집본 기준 재대조(UI 인용 · 유스케이스 020-01 문구), 요구사항정의서 1.2 의 SW 요구사항 배정, 재학습 반영 방식 · 첫 운영 모델 절차를 아키텍처 설계서로 넘김. IS-01 · IS-03 확정(Streamlit, SQLite + JSONL)을 결정 5 근거 · Operation Dashboard 개요 · 1장 비고에 반영 |

| 시스템명 | 서브시스템명 | 단계명 | 작성일자 | 버전 |
|---|---|---|---|---|
| AI 코딩 에이전트 실행 궤적 기반 반복 한도 도달 예측 및 조기 중단 시스템 | 궤적 분석(SS_ANL_010) · 실행 감시(SS_MON_020) · 운영 관리(SS_OPS_030) | 설계 | 2026.10.31 | 0.2 |

---

## 1. 컴포넌트 구조도

※ 서브시스템마다 그 유스케이스에서 실제로 일어나는 호출만 그렸다. 화살표는 "부르는 쪽 → 불리는 쪽"이다. 계층은 작성 사례의 구분(Biz Logic · Integration)에 운영자 화면을 위한 Presentation 을 더했다.

| 구조도 | 컴포넌트 ID | 관련 유스케이스 ID |
|---|---|---|
| 궤적 분석 | SS_CO_010 · 020 · 030 · 040 · 060 · 090 | SS_UCD_010 |
| 실행 감시 | SS_CO_010 · 020 · 030 · 050 · 060 · 070 · 080 · 090 · 100 | SS_UCD_020 |
| 운영 관리 | SS_CO_030 · 060 · 090 · 100 | SS_UCD_030 |

### 1.1 궤적 분석 (SS_UCD_010)

```mermaid
flowchart LR
  A((분석 담당자))
  DS[(공개 궤적 데이터셋)]
  subgraph BIZ[Biz Logic]
    TM[SS_CO_010<br/>Trajectory Manager]
    FE[SS_CO_020<br/>Feature Extractor]
    PM[SS_CO_030<br/>Prediction Model]
    MA[SS_CO_040<br/>Model Analyzer]
    DE[SS_CO_060<br/>Decision Engine]
    HM[SS_CO_090<br/>History Manager]
  end
  A --> TM
  A --> FE
  A --> MA
  TM --> DS
  FE --> TM
  MA --> TM
  MA --> FE
  MA --> PM
  MA --> HM
  MA --> DE
  DE --> PM
```
- 분석 담당자가 적재 · 검증(010-01 · 02)은 Trajectory Manager, 특징 추출(010-03)은 Feature Extractor, 학습 · 평가 · 기준 도출 · 재학습(010-04 ~ 07)은 Model Analyzer 로 실행한다. 분석 담당자용 화면은 없다 — 사용자 인터페이스 설계서는 운영 관리(SS_OPS_030) 화면만 다룬다. 분석 기능을 어떻게 실행하는지는 아키텍처 설계서에서 정한다. (0.1 은 "명령줄로 실행한다(UI 설계서 결정 1)"라고 적었으나 그 결정은 비교용 초안에만 있고 편집본에는 없다.)
- 재학습(010-07)만 운영 쪽에 닿는다 — 운영 중 모은 실행을 History Manager 에서 꺼내고, 운영 모델 · 곡선을 Decision Engine 에서 받아 새 모델이 이전 이상일 때만 운영 모델 교체 대상이 된다(`operating_pair` · `set_model` · `current_policy`). 자동으로 바꿀지 승인 뒤 바꿀지는 아키텍처 설계서에서 정한다(클래스 설계서 `set_model`).

### 1.2 실행 감시 (SS_UCD_020)

```mermaid
flowchart LR
  AG((AI 코딩 에이전트))
  subgraph PRE[Presentation]
    OD[SS_CO_100<br/>Operation Dashboard]
  end
  subgraph BIZ[Biz Logic]
    AM[SS_CO_050<br/>Agent Monitor]
    FE[SS_CO_020<br/>Feature Extractor]
    DE[SS_CO_060<br/>Decision Engine]
    PM[SS_CO_030<br/>Prediction Model]
    EC[SS_CO_070<br/>Execution Controller]
    HM[SS_CO_090<br/>History Manager]
    TM[SS_CO_010<br/>Trajectory Manager]
  end
  subgraph INT[Integration]
    HA[SS_CO_080<br/>Harness Adapter]
  end
  AG <--> HA
  HA --> AM
  AM --> FE
  AM --> DE
  AM --> HM
  DE --> FE
  DE --> PM
  DE --> HM
  DE --> EC
  DE --> OD
  EC --> HA
  EC --> DE
  EC --> AM
  EC --> HM
  EC --> OD
  HM --> TM
```
- 한 스텝의 흐름은 Harness Adapter → Agent Monitor(누적) → Decision Engine(판정 시점에 한 번) → Execution Controller(STOP 이고 미개입이 아닐 때) → Harness Adapter(중단 신호)다.
- 에이전트 프레임워크에 기대는 곳은 Harness Adapter 하나다. 프레임워크를 더하면(SCR.EXT.001) 그 구현체만 늘어난다.

### 1.3 운영 관리 (SS_UCD_030)

```mermaid
flowchart LR
  O((운영자))
  subgraph PRE[Presentation]
    OD[SS_CO_100<br/>Operation Dashboard]
  end
  subgraph BIZ[Biz Logic]
    DE[SS_CO_060<br/>Decision Engine]
    PM[SS_CO_030<br/>Prediction Model]
    HM[SS_CO_090<br/>History Manager]
  end
  O --> OD
  OD --> DE
  OD --> HM
  DE --> PM
```
- 정책 설정(030-01)과 통계의 오중단 수(030-03)는 Decision Engine 의 정책 관리(`PolicyManager`)가 운영 곡선에서 읽는다. 목록 · 상세 · 통계(030-02 · 03)는 History Manager 가 돌려준다.

※ **서로 부르는 컴포넌트 쌍**(결정 10) — 클래스 설계서 1.0 의 흐름에서 세 쌍이 나온다.
- Decision Engine ↔ Execution Controller: Decision Engine 이 `stop` 을 부르고, Execution Controller 는 넘겨받은 판정의 사유(`Decision.reason`)를 읽어 중단 신호에 붙인다. 판정 객체를 인자로 넘기는 것이 원인이다.
- Agent Monitor ↔ Decision Engine: Agent Monitor 가 `bind` · `decide` 를 부르고, Decision Engine 은 넘겨받은 세션의 속성(`model` · `curve` · `extractor` · `decided`)을 채운다. 감시 세션 → 판정 → 중단을 거쳐 Execution Controller 가 같은 세션을 마감하는(`MonitorSession.close`) 고리도 같은 원인이다.
- Decision Engine ↔ Operation Dashboard: 화면이 정책을 읽고 쓰는데(`preview` · `apply`), 판정은 미개입 STOP 을 화면에 통보한다(`notify`). Execution Controller 의 중단 실패 통보도 같다.

Streamlit 화면은 다른 컴포넌트가 직접 부를 수 없으므로(화면은 조작이나 새로 고침 때만 다시 그려진다) `notify` 는 "판정 엔진이 알림을 이력 저장소(SQLite)에 기록하고 화면이 다시 그려질 때 읽는" 방식이 유력하다 — 그러면 Decision Engine ↔ Operation Dashboard 쌍은 저장소를 거쳐 끊긴다. 이 방식의 확정과 함께, 통보를 이벤트로 바꿀지, 세션을 Agent Monitor 에서만 고치게 할지, 판정 대신 사유만 넘길지는 아키텍처 설계서에서 정한다.

※ `HarnessAdapter.subscribe` 를 누가 부르는지는 클래스 설계서에 없다(정의만 있다). 시스템을 띄울 때 감시자와 하네스를 잇는 조립 코드가 부르는 것으로 보고, 부르는 주체는 아키텍처 설계서에서 정한다(`sweep_idle` 과 같은 처리). 0.1 은 "감시자가 자신을 등록한다"고 적어 Agent Monitor ↔ Harness Adapter 를 세 번째 쌍으로 셌으나 근거 없는 추정이었고, Agent Monitor 의 Required 에도 없어 문서 안에서 맞지 않았다(검토 2.1, 2026.10.31). Decision Engine ↔ Execution Controller 는 0.1 이 빠뜨렸던 쌍이다(검토 2.2) — 쌍 수는 그대로 셋이다.

---

## 2. 컴포넌트 목록

> 관련 유스케이스 ID 는 `SS_UCD_` 를 뗀 번호다(클래스 설계서 목록과 같은 표기). 내부 클래스가 등장하는 유스케이스를 모은 것이다.

| 컴포넌트 ID | 컴포넌트명 | 개요 | 관련 유스케이스 ID |
|---|---|---|---|
| SS_CO_010 | Trajectory Manager | 공개 데이터셋의 OpenHands 실행 궤적을 적재해 공통 형식으로 바꾸고, 학습에 쓸 수 있도록 품질을 검증한다. 궤적 · 스텝 자료형을 제공한다 | 010-01 · 02 · 03 · 05 · 06 · 07, 020-01 · 04 |
| SS_CO_020 | Feature Extractor | 궤적에서 반복 한도 도달 예측에 쓰는 특징값을 뽑는다. 오프라인 배치와 온라인 누적이 같은 정의를 쓴다 | 010-03 · 05 · 06 · 07, 020-01 · 02 |
| SS_CO_030 | Prediction Model | 특징값으로 반복 한도 도달 확률을 예측하고, 그 모델과 짝인 비용별 임계값 곡선을 담는다 | 010-04 · 05 · 06 · 07, 020-02, 030-01 · 03 |
| SS_CO_040 | Model Analyzer | 예측 모델을 학습 · 평가하고, 판정 시점과 비용별 임계값을 도출하며, 운영 데이터로 재학습해 나을 때만 운영에 올린다 | 010-04 · 05 · 06 · 07 |
| SS_CO_050 | Agent Monitor | 실행 중인 에이전트의 스텝을 받아 감시 세션의 상태와 특징값을 갱신하고, 판정 시점에 판정을 호출한다 | 020-01 · 02 · 03 · 04 |
| SS_CO_060 | Decision Engine | 예측 확률과 정책이 정한 임계값을 비교해 CONTINUE · STOP 을 정하고, 중단 정책과 운영 모델 · 곡선을 관리한다 | 010-07, 020-01 · 02 · 03 · 04, 030-01 · 03 |
| SS_CO_070 | Execution Controller | STOP 판정 시 에이전트에 중단 신호를 보내고, 실패하면 대체 종료 · 실패 기록 · 운영자 통보로 대응한다 | 020-02 · 03 · 04 |
| SS_CO_080 | Harness Adapter | 에이전트 프레임워크와 실행 사건(시작 · 스텝 · 종료)과 중단 신호를 주고받는다. 프레임워크에 기대는 유일한 곳이다 | 020-01 · 03 |
| SS_CO_090 | History Manager | 감시 · 판정 · 중단 · 종료 이력과 예상 절감 스텝을 저장하고, 운영 중 받은 스텝을 궤적으로 남긴다 | 010-07, 020-01 · 02 · 03 · 04, 030-02 · 03 |
| SS_CO_100 | Operation Dashboard | 운영자가 중단 정책을 설정하고 감시 결과와 운영 통계를 조회하는 화면이다. 판정 · 중단 실패 알림을 띄운다 | 020-02 · 03, 030-01 · 02 · 03 |

> 계획서 2.3.5 와 다른 곳: Trajectory Manager 개요에 "자료형 제공", Prediction Model 에 "임계값 곡선", Decision Engine 에 "중단 정책 · 운영 모델 관리"를 더했다(결정 4 · 5). Model Analyzer · Harness Adapter 는 계획서에 없다(결정 1). 나머지 5개(Feature Extractor · Agent Monitor · Execution Controller · History Manager · Operation Dashboard)는 계획서 문장의 책임을 그대로 두고 클래스 설계서에서 정한 동작(같은 특징 정의 · 판정 호출 · 실패 대응 · 궤적 저장 · 알림)만 덧붙였다.

---

## 3. 컴포넌트 명세

### SS_CO_010 Trajectory Manager

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_010 |
| 컴포넌트명 | Trajectory Manager |
| 컴포넌트 개요 | 공개 데이터셋에서 실행 궤적을 묶음 단위로 내려받아 민감정보를 지우고 공통 스키마로 바꿔 저장한다. 실패 건은 건너뛰고 따로 다시 적재한다. 저장한 궤적을 검증해 결함 건을 사유와 함께 학습 · 평가 대상에서 뺀다(삭제하지 않는다). 궤적(`Trajectory`) · 스텝(`Step`)은 모든 컴포넌트가 주고받는 자료형이다. **구현 요구사항**: SFR.DAT.001 · SFR.DAT.002 · QUR.DAT.001 · SFR.QUA.001 · SFR.QUA.002 · QUR.SEC.001 — 1.2 에서 더해진 SWFR.DAT.004(공개 데이터셋 적재 · 실패 건 재적재)와 SWFR.QUA.003(검증 시점 · 집계 · 같은 입력에 같은 결과)도 여기서 구현한다 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_010-01 | TrajectoryManager | 적재 · 공통 스키마 변환 · 민감정보 제거 · 실패 건 재적재 · 저장 궤적 조회 |
| SS_DC_010-02 | QualityValidator | 스키마 누락 · 순서 역전 · 종료 상태 누락, 운영 데이터의 라벨 미확인 · 판정 불가 · 비정상 종료를 검사해 제외한다 |
| SS_DC_000-01 | Trajectory | 공통 스키마 궤적. 학습 한도(100) 기준 라벨을 계산한다 |
| SS_DC_000-02 | Step | 스텝 하나 — 도구 종류 · 입력값 · 관측 길이 · 오류 여부 · 하네스 스텝 식별자 |
| SS_DC_010-09 | LoadReport | 적재 결과 — 처리 · 실패 건수와 실패 목록 |
| SS_DC_010-10 | ValidationReport | 검증 결과 — 통과 건수 · 사유별 제외 건수 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_010 | ITrajectoryManager | TrajectoryManager.load | Serviced |
| | | TrajectoryManager.reload_failed | Serviced |
| | | TrajectoryManager.saved_trajectories | Serviced |
| | | TrajectoryManager.mask_secrets | Serviced |
| | | QualityValidator.validate_all | Serviced |
| | | Trajectory.label | Serviced |
| | | Trajectory.prefix | Serviced |

※ Required 없음 — 공개 데이터셋은 컴포넌트가 아니라 액터(SS_AC_040)다.

### SS_CO_020 Feature Extractor

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_020 |
| 컴포넌트명 | Feature Extractor |
| 컴포넌트 개요 | 스텝을 의도 범주(탐색 · 실행 · 편집 · 사고 · 기타 · 미분류)에 대응시키고, 기준 시점까지의 관측 구간에서 특징 7종을 계산한다. 오프라인은 궤적 단위 배치(`extract` · `extract_all`), 온라인은 스텝 단위 누적(`update` → `finalize`)이며 같은 클래스 · 같은 사상표를 쓴다 — 학습과 판정의 특징값이 같아야 하기 때문이다. **구현 요구사항**: SFR.FEA.001 · SFR.FEA.002 · QUR.EVL.001 · SIR.INT.002 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_000-04 | FeatureExtractor | 배치 · 누적 특징 계산. 기준 시점 · 관측 구간은 생성할 때 정한다 |
| SS_DC_000-03 | IntentMapper | 도구 이름 · 셸 첫 토큰 · 편집 하위 명령 → 의도 범주. 사상표는 설정 파일에서 적재한다 |
| SS_DC_000-05 | FeatureVector | 특징 7종과 산출 조건(기준 시점 · 관측 구간) |
| SS_DC_000-08 | FeatureState | 온라인 누적 상태 — 휴면 중에도 유지한다 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_020 | IFeatureExtractor | FeatureExtractor 생성 | Serviced |
| | | FeatureExtractor.extract | Serviced |
| | | FeatureExtractor.extract_all | Serviced |
| | | FeatureExtractor.update | Serviced |
| | | FeatureExtractor.finalize | Serviced |
| | | FeatureState.unclassified_ratio | Serviced |
| | | IntentMapper.load | Serviced |
| | | Trajectory.prefix (SS_CO_010) | Required |
| | | Trajectory.label (SS_CO_010) | Required |

### SS_CO_030 Prediction Model

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_030 |
| 컴포넌트명 | Prediction Model |
| 컴포넌트 개요 | 특징값을 받아 반복 한도 도달 확률(0~1)과 기여 특징 상위 2~3개를 돌려준다. 모델은 학습 조건(판정 시점 · 관측 구간 · 데이터 버전 · 파라미터)과 함께 저장한다. 그 모델의 확률로 만든 비용별 임계값 곡선을 함께 담는다 — 곡선은 모델과 한 쌍으로만 쓰인다(결정 4). **구현 요구사항**: SFR.MOD.001 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_000-06 | PredictionModel | 학습 · 예측 · 저장 · 적재. 판정 시점은 모델의 학습 조건이다 |
| SS_DC_000-07 | Prediction | 예측 확률과 기여 특징 상위 2~3개 |
| SS_DC_010-06 | ThresholdCurve | 오중단 비용별 임계값 곡선. 비용에 대응하는 점을 읽기만 하고 다시 계산하지 않는다 |
| SS_DC_010-08 | CurvePoint | 곡선의 점 — 비용 · 임계값 · 예상 절감 · 오중단 수 · 기대 손익 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_030 | IPredictionModel | PredictionModel.fit | Serviced |
| | | PredictionModel.predict | Serviced |
| | | PredictionModel.predict_proba | Serviced |
| | | PredictionModel.save | Serviced |
| | | PredictionModel.load | Serviced |
| | | ThresholdCurve.threshold_for | Serviced |

※ Required 오퍼레이션은 없다. `predict` 가 Feature Extractor 의 자료형 `FeatureVector` 를 받는다.

### SS_CO_040 Model Analyzer

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_040 |
| 컴포넌트명 | Model Analyzer |
| 컴포넌트 개요 | 특징 표를 저장소 단위로 나눠(같은 저장소가 학습셋 · 평가셋에 함께 들어가지 않게, 데이터가 늘어도 기존 소속 유지) 모델을 학습하고, 누수 · 특징 일치 검사를 통과하면 AUC 를 잰다. 시점별로 성능 · 절감을 재 판정 시점을 권하고, 평가셋에서 기대 손익이 최대인 비용별 임계값 곡선을 만든다. 운영 데이터로 재학습해 정책 비용에서 기대 손익이 이전 이상인 모델만 운영 모델로 올린다 — 자동으로 올릴지 승인 뒤 올릴지는 아키텍처 설계서에서 정한다. 계획서 2.3.5 에 없는 컴포넌트다(결정 1 · 3). **구현 요구사항**: SFR.MOD.002 · SPR.MOD.001 · SFR.EVL.001 · QUR.EVL.001 · SFR.DEC.001 · SFR.DEC.002 · SFR.POL.002 · SFR.MGT.001 · SFR.MGT.002 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_010-03 | ModelTrainer | 평가셋 저장소를 뺀 학습셋에서 학습 대상을 골라 학습한다 |
| SS_DC_010-04 | ModelEvaluator | 저장소 단위 분할 · 누수 검사 · 특징 일치 검사 · AUC 측정 · 모델 비교 |
| SS_DC_010-05 | DecisionCriteriaAnalyzer | 시점별 분석과 모델별 비용-임계값 곡선 생성 |
| SS_DC_010-07 | DatasetUpdater | 라벨이 확인된 운영 실행으로 데이터를 갱신하고 재학습 · 비교 · 반영한다 |
| SS_DC_010-11 | EvaluationReport | AUC 와 측정 조건(기준 시점 · 관측 구간 · 특징 정의 · 데이터 버전 · 모집단 · 분할) |
| SS_DC_010-12 | UpdateReport | 신규 건수 · 미개입 비율 · 반영 여부 · 비교 근거 · 미반영 사유 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_040 | IModelAnalyzer | ModelTrainer.train | Serviced |
| | | ModelEvaluator.evaluate | Serviced |
| | | ModelEvaluator.compare | Serviced |
| | | DecisionCriteriaAnalyzer.analyze | Serviced |
| | | DecisionCriteriaAnalyzer.curve_for | Serviced |
| | | DatasetUpdater.update | Serviced |
| | | QualityValidator.validate_all (SS_CO_010) | Required |
| | | FeatureExtractor 생성 · extract · extract_all · update · finalize (SS_CO_020) | Required |
| | | PredictionModel.fit · predict_proba · save (SS_CO_030) | Required |
| | | HistoryManager.list_runs · load_trajectory, RunRecord.label_available (SS_CO_090) | Required |
| | | DecisionEngine.operating_pair · set_model, PolicyManager.current_policy (SS_CO_060) | Required |

※ `ModelEvaluator.split_by_repo` 는 공개 오퍼레이션이지만 이 컴포넌트 안(학습 · 평가 · 곡선 생성)에서만 부르므로 인터페이스에 올리지 않았다(결정 8).

### SS_CO_050 Agent Monitor

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_050 |
| 컴포넌트명 | Agent Monitor |
| 컴포넌트 개요 | 실행 시작 때 감시 세션을 열어 그때의 운영 모델 · 곡선을 묶고, 스텝마다 중복을 거르고 특징을 누적하며 처리 시간을 잰다. 미분류 비율이 한계를 넘으면 판정 불가로 마감하고, 판정 시점에 한 번 판정을 부른다. 스텝이 끊긴 세션은 마감하지 않고 휴면으로 보존했다가 스텝이 다시 오면 이어 감시한다. **구현 요구사항**: SFR.MON.001 · SPR.MON.001 · SFR.MON.002 · QUR.INT.001 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_020-01 | AgentMonitor | 실행 사건 처리 · 휴면 전환 |
| SS_DC_020-02 | MonitorSession | 감시 세션 — 상태 · 마감 사유 · 한도 · 저장소 · 묶은 모델 · 곡선 · 추출기 · 누적 상태 · 처리 시간 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_050 | IAgentMonitor | AgentMonitor.on_start | Serviced |
| | | AgentMonitor.on_step | Serviced |
| | | AgentMonitor.on_end | Serviced |
| | | AgentMonitor.sweep_idle | Serviced |
| | | MonitorSession.close | Serviced |
| | | FeatureExtractor.update, FeatureState.unclassified_ratio (SS_CO_020) | Required |
| | | DecisionEngine.bind · decide (SS_CO_060) | Required |
| | | HistoryManager.record_end (SS_CO_090) | Required |

※ `sweep_idle` 은 스텝이 '오지 않는' 것을 감지하므로 주기적으로 불러야 한다. 부르는 주체와 주기는 아키텍처 설계서에서 정한다(클래스 설계서와 같음).

### SS_CO_060 Decision Engine

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_060 |
| 컴포넌트명 | Decision Engine |
| 컴포넌트 개요 | 세션이 묶은 모델로 확률을 내고, 세션 곡선에서 지금 정책의 비용으로 읽은 임계값과 비교해 CONTINUE · STOP 을 정한다. STOP 이면 미개입 표본인지 무작위로 정해, 미개입이 아니면 중단을 부르고 미개입이면 운영자에게 통보만 한다. 운영자가 정한 비용 · 미개입 비율로 정책을 만들고, 운영 모델과 곡선을 한 쌍으로 관리한다 — 판정 시점이 다른 쌍은 받지 않고, 바뀐 쌍은 새로 여는 세션부터 쓴다. **구현 요구사항**: SFR.POL.001 · SFR.POL.003 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_020-03 | DecisionEngine | 판정 · 미개입 추출 · 세션에 모델 묶기 · 운영 모델 교체 |
| SS_DC_020-04 | Decision | 판정 결과와 근거 — 확률 · 임계값 · 판정 시점 · 기여 특징 · 미개입 여부와 비율 |
| SS_DC_030-01 | PolicyManager | 운영 곡선을 들고 비용 → 임계값 미리보기 · 정책 적용 · 곡선 교체 |
| SS_DC_030-02 | StopPolicy | 적용 중인 정책 — 오중단 비용 · 임계값 · 미개입 비율(기본 1.0, 권고 전용) |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_060 | IDecisionEngine | DecisionEngine.bind | Serviced |
| | | DecisionEngine.decide | Serviced |
| | | DecisionEngine.operating_pair | Serviced |
| | | DecisionEngine.set_model | Serviced |
| | | PolicyManager.preview | Serviced |
| | | PolicyManager.apply | Serviced |
| | | PolicyManager.current_policy | Serviced |
| | | Decision.reason | Serviced |
| | | FeatureExtractor 생성 · finalize (SS_CO_020) | Required |
| | | PredictionModel.predict, ThresholdCurve.threshold_for (SS_CO_030) | Required |
| | | HistoryManager.record_decision (SS_CO_090) | Required |
| | | ExecutionController.stop (SS_CO_070) | Required |
| | | OperationDashboard.notify (SS_CO_100) | Required |

※ `PolicyManager.load_curve` 는 `set_model` 이 안에서 부른다 — 모델과 곡선의 교체가 이 컴포넌트 안에서 함께 끝난다(결정 5).

※ 운영 모델을 처음 올리는 절차는 어느 유스케이스에도 없다. 분석 담당자가 후보마다 `curve_for` 로 곡선을 만들어 고른 뒤 `set_model` 을 부르는 것으로 보고, 부르는 주체와 재학습 결과를 자동으로 반영할지 승인 뒤 반영할지는 아키텍처 설계서에서 정한다(클래스 설계서 `set_model` 과 같음). `on_start` · `bind` 의 사전조건 "운영 모델과 곡선이 설정되어 있다"가 이 절차에 기댄다.

### SS_CO_070 Execution Controller

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_070 |
| 컴포넌트명 | Execution Controller |
| 컴포넌트 개요 | STOP 판정을 받으면 프레임워크의 정상 중단 신호를 중단 사유와 함께 보낸다. 신호가 전달되지 않으면 대체 종료 수단을 쓰고, 그래도 안 되면 실패 상태와 원인을 기록하고 운영자에게 통보한다. 자연 종료가 먼저 적용됐으면 절감 0으로 기록한다. 중단했거나 중단에 실패한 세션은 그 사유로 바로 마감한다 — 중단된 실행은 종료 사건이 오지 않을 수 있다(docs/17 PoC). **구현 요구사항**: SFR.INT.001 · QUR.INT.001 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_020-05 | ExecutionController | 중단 신호 · 대체 종료 · 중단 결과 기록 · 실패 통보 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_070 | IExecutionController | ExecutionController.stop | Serviced |
| | | HarnessAdapter.send_stop · force_stop (SS_CO_080) | Required |
| | | HistoryManager.record_stop · record_stop_failure · record_end (SS_CO_090) | Required |
| | | MonitorSession.close (SS_CO_050) | Required |
| | | Decision.reason (SS_CO_060) | Required |
| | | OperationDashboard.notify (SS_CO_100) | Required |

### SS_CO_080 Harness Adapter

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_080 |
| 컴포넌트명 | Harness Adapter |
| 컴포넌트 개요 | 에이전트 프레임워크의 Hook · Callback · SDK 로 실행 시작 · 스텝 · 종료 사건을 받아 감시자에게 넘기고, 정상 중단 신호와 대체 종료를 보낸다. 다른 컴포넌트는 프레임워크를 직접 보지 않고 이 인터페이스만 본다 — 연동 방식이 바뀌어도 고칠 곳이 구현체 하나이고, 프레임워크를 더할 때 구현체만 더한다. 1차 대상은 OpenHands 다. 계획서 2.3.5 에 없는 컴포넌트다(결정 1). **구현 요구사항**: SIR.INT.001 · SFR.INT.001 · SCR.EXT.001 — 1.2 에서 SWIR.INT.001 이 종료 사건(종료 상태 포함) 수신을 명시했다 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| — | (OpenHands 연동 구현체) | `HarnessAdapter` 를 구현한다. 클래스 설계서에 없다 — 구현체는 연동 PoC(docs/17) 결과로 아키텍처 설계서에서 정한다 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_080 | HarnessAdapter | HarnessAdapter.subscribe | Serviced |
| | | HarnessAdapter.send_stop | Serviced |
| | | HarnessAdapter.force_stop | Serviced |
| | | AgentMonitor.on_start · on_step · on_end (SS_CO_050) | Required |

※ 인터페이스 클래스가 클래스 설계서의 `SS_DC_020-06 HarnessAdapter`(종류: 인터페이스) 그 자체라 이름에 `I` 를 붙이지 않았다.

### SS_CO_090 History Manager

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_090 |
| 컴포넌트명 | History Manager |
| 컴포넌트 개요 | 실행마다 판정 결과와 근거, 중단 여부 · 시각 · 예상 절감 스텝(한도 − 중단 시점, 자연 종료면 0), 중단 실패 원인, 종료 상태 · 마감 사유 · 종료 시각을 기록한다. 종료 때 받은 스텝을 민감정보를 지운 뒤 공통 스키마 궤적(한도 · 저장소 포함)으로 저장해 재학습 입력으로 쓴다. 조회 · 통계와 재학습이 이 기록을 읽는다. **구현 요구사항**: SFR.LOG.001 · SFR.LOG.002 · QUR.SEC.001 — 1.2 의 SWFR.LOG.003(이력 생성 시점)은 `record_decision`(판정) · `record_stop` · `record_stop_failure`(중단) · `record_end`(종료 사건, 중단된 실행은 중단 처리 때) 가 나눠 맡는다 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_020-07 | HistoryManager | 판정 · 중단 · 종료 기록, 목록 · 상세 · 통계 조회, 운영 궤적 꺼내기 |
| SS_DC_020-08 | RunRecord | 실행 하나의 이력 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_090 | IHistoryManager | HistoryManager.record_decision | Serviced |
| | | HistoryManager.record_stop | Serviced |
| | | HistoryManager.record_stop_failure | Serviced |
| | | HistoryManager.record_end | Serviced |
| | | HistoryManager.list_runs | Serviced |
| | | HistoryManager.run_detail | Serviced |
| | | HistoryManager.load_trajectory | Serviced |
| | | HistoryManager.stats | Serviced |
| | | RunRecord.label_available | Serviced |
| | | TrajectoryManager.mask_secrets (SS_CO_010) | Required |

### SS_CO_100 Operation Dashboard

| 항목 | 내용 |
|---|---|
| 컴포넌트 ID | SS_CO_100 |
| 컴포넌트명 | Operation Dashboard |
| 컴포넌트 개요 | 운영자가 비용을 입력해 임계값 · 예상 절감 · 예상 오중단을 미리 보고 미개입 비율과 함께 정책을 적용한다. 실행별 상태 목록과 판정 근거, 전체 · 중단 실행 수와 절감 스텝(추정값)을 보여 준다. 미개입 STOP 과 중단 실패를 알린다. 화면 구성은 사용자 인터페이스 설계서(SS_SC_030-01 ~ 04), 구현 기술은 Streamlit(Python)이다(계획서 IS-01, 2026.10.31 확정 — 별도 웹 프런트엔드 없이 정책 설정 · 목록 · 상세 · 통계를 만든다). 이력은 SQLite(실행 상태 · 판정 결과 검색)와 JSONL(긴 실행 궤적)에 둔다(IS-03 — History Manager 의 저장 방식). **구현 요구사항**: SFR.UI.001 · SFR.UI.002 · SFR.UI.003 · SFR.POL.003 |

**내부 클래스**

| ID | 클래스명 | 설명 |
|---|---|---|
| SS_DC_030-03 | OperationDashboard | 정책 설정 · 감시 결과 · 운영 통계 화면과 알림 |

**인터페이스 클래스**

| ID | 인터페이스명 | 오퍼레이션명 | 구분 |
|---|---|---|---|
| SS_IC_100 | IOperationDashboard | OperationDashboard.open_policy | Serviced |
| | | OperationDashboard.preview_policy | Serviced |
| | | OperationDashboard.apply_policy | Serviced |
| | | OperationDashboard.show_runs | Serviced |
| | | OperationDashboard.show_run | Serviced |
| | | OperationDashboard.show_stats | Serviced |
| | | OperationDashboard.notify | Serviced |
| | | PolicyManager.preview · apply · current_policy (SS_CO_060) | Required |
| | | HistoryManager.list_runs · run_detail · stats (SS_CO_090) | Required |

> 요구사항 배정 확인: 위 10개 개요의 구현 요구사항을 합치면 시스템 요구사항 33건이 모두 나온다(QUR.EVL.001 은 020 · 040, SFR.POL.003 은 060 · 100, QUR.SEC.001 은 010 · 090, SFR.INT.001 · QUR.INT.001 은 070 과 각각 080 · 050 에 겹친다 — 5건). 요구사항정의서 1.2 는 시스템 요구사항을 늘리지 않았다 — SW 요구사항 3건(SWFR.DAT.004 · QUA.003 · LOG.003)이 기존 SFR 아래에 더해졌고 위 개요에 적었다. 1.2 의 "사용자 요구사항" 시트(17건)는 시스템 요구사항의 출처를 잇는 앞단계라 컴포넌트에 직접 배정하지 않는다 — 추적은 사용자 요구사항 → SFR → 컴포넌트로 이어진다.

---

## 4. 인터페이스 명세

※ Serviced 오퍼레이션마다 작성했다. 파라미터 · 반환값의 타입은 클래스 설계서 4절과 같다(Python 표기). 사전 · 사후조건은 유스케이스 명세서의 전제조건 · 종료조건과 클래스 설계서의 오퍼레이션 설명에서 옮겼다.

### SS_IC_010 ITrajectoryManager

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| TrajectoryManager.load | 공개 데이터셋을 묶음 단위로 내려받아 민감정보 제거 · 스텝 추출 · 공통 스키마 변환 후 묶음마다 저장한다. 실패 건은 건너뛰고 계속한다 | 공개 데이터셋에 접근할 수 있고 저장 공간이 확보되어 있다(010-01) | 궤적이 공통 스키마로 저장되고, 처리 건수 · 실패 건수 · 실패 사유가 기록된다(010-01) | 1) source: str — 데이터셋 위치 | LoadReport |
| TrajectoryManager.reload_failed | 앞선 적재의 실패 건만 다시 적재한다 | 앞선 적재의 실패 목록이 있다 | 실패 건의 재적재 결과가 기록된다 | 없음 | LoadReport |
| TrajectoryManager.saved_trajectories | 저장한 궤적을 묶음 단위로 꺼내 주는 반복 가능 객체를 돌려준다. 반복할 때마다 처음부터 다시 읽는다. 품질 검증에서 제외된 궤적은 뺀다 | 적재된 궤적이 있다 | 없음(읽기만 한다) | 없음 | Iterable[Trajectory] |
| TrajectoryManager.mask_secrets | 인증정보 · 민감정보를 지운다. 적재와 운영 궤적 저장(History Manager)이 같은 규칙을 쓴다 | 없음 | 돌려준 값에 규칙에 걸린 인증정보 · 민감정보가 남지 않는다 | 1) raw: dict — 원본 실행 기록 | dict |
| QualityValidator.validate_all | 궤적마다 결함을 검사해 결함 건을 사유와 함께 학습 · 평가 대상에서 빼고 결과를 집계한다 | 궤적 데이터 적재(010-01)가 끝났다 | 궤적별로 통과 또는 제외가 판정되고, 제외된 건은 사유와 함께 기록된다(010-02). 삭제하지 않는다 | 1) trajs: Iterable[Trajectory] | ValidationReport |
| Trajectory.label | 학습 한도(100) 기준 반복 한도 도달 라벨을 돌려준다. 실행 한도가 더 크면 궤적 길이로 다시 매기고, 더 작거나 결과를 모르면 None | 없음 | 없음 | 없음 | int \| None |
| Trajectory.prefix | 앞 k개 스텝 — 기준 시점까지의 관측 구간 | 없음 | 없음 | 1) k: int | list[Step] |

### SS_IC_020 IFeatureExtractor

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| FeatureExtractor 생성 | 기준 시점 · 관측 구간을 정해 추출기를 만든다. 두 값은 이후 바뀌지 않는다 | 의도 범주 사상표가 적재되어 있다(020-01) | 추출기의 산출 조건이 정해진다 | 1) timepoint: int — 기준 시점(기본 40)<br/>2) window: int \| None — 관측 구간 | FeatureExtractor |
| FeatureExtractor.extract | 기준 시점까지의 스텝으로 특징 7종을 한 번에 계산하고 산출 조건을 담는다 | 추출기가 생성되어 있다 | 없음 | 1) steps: list[Step] | FeatureVector |
| FeatureExtractor.extract_all | 궤적마다 extract 를 돌려 궤적 ID · 저장소 · 특징값 · 라벨 · 산출 조건을 한 행으로 하는 표를 만들고 저장한다 | 품질 검증을 통과한 궤적이 준비되고 기준 시점 · 관측 구간이 지정되어 있다(010-03) | 궤적별 특징값과 산출 조건이 저장된다 | 1) trajs: Iterable[Trajectory] | DataFrame |
| FeatureExtractor.update | 스텝 하나를 의도 범주에 대응시키고 누적한다 | 추출기가 생성되어 있다 | state 에 스텝이 누적된다 | 1) state: FeatureState<br/>2) step: Step | FeatureState |
| FeatureExtractor.finalize | 누적 상태를 특징 벡터로 바꾼다. 같은 스텝이면 extract 와 값이 같다 | 추출기가 생성되어 있다 | 없음 | 1) state: FeatureState | FeatureVector |
| FeatureState.unclassified_ratio | 미분류 스텝 비율을 돌려준다 | 없음 | 없음 | 없음 | float |
| IntentMapper.load | 사상표를 설정 파일에서 적재한다. 운영 중에도 항목을 더하거나 고칠 수 있다 | 사상표 파일이 있다 | 이후 분류가 새 사상표를 따른다 | 1) path: str | 없음 |

### SS_IC_030 IPredictionModel

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| PredictionModel.fit | 학습한다 | 학습 대상을 고른 학습셋이 준비되어 있다(ModelTrainer) | 모델이 학습된다 | 1) X: DataFrame<br/>2) y: Series | 없음 |
| PredictionModel.predict | 반복 한도 도달 확률과 기여 특징 상위 2~3개를 돌려준다 | 학습된 모델이고, fv 의 산출 조건이 모델의 학습 조건과 같다 | 없음 | 1) fv: FeatureVector | Prediction |
| PredictionModel.predict_proba | 평가셋을 한꺼번에 예측한다 | 학습된 모델이다 | 없음 | 1) X: DataFrame | list[float] |
| PredictionModel.save | 모델과 학습 조건을 저장한다 | 학습된 모델이다 | 모델과 학습 조건이 저장된다(010-04) | 1) path: str | 없음 |
| PredictionModel.load | 저장된 모델을 적재한다 | path 에 저장된 모델이 있다 | 없음 | 1) path: str | PredictionModel |
| ThresholdCurve.threshold_for | 오중단 비용에 대응하는 점을 곡선에서 읽는다. 다시 계산하지 않는다 | 곡선에 그 비용의 점이 있다 — 정책 설정 화면이 입력 비용을 "운영 곡선에서 조회 가능한 비용"으로 검증한다(사용자 인터페이스 설계서 SS_SC_030-01 `inpFalseStopCost`) | 없음 | 1) cost: float | CurvePoint |

### SS_IC_040 IModelAnalyzer

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| ModelTrainer.train | 평가셋 저장소를 뺀 학습셋에서 학습 대상을 고른 뒤 학습하고 학습 조건과 함께 저장한다 | 특징과 라벨(반복 한도 도달 여부)이 준비되어 있다(010-04) | 학습된 모델이 학습 조건과 함께 저장된다(010-04) | 1) dataset: DataFrame — 특징 표<br/>2) model_type: str = "logistic" | PredictionModel |
| ModelEvaluator.evaluate | 저장소 단위 분리 → 누수 검사 → 특징 일치 검사를 통과하면 평가셋 AUC 를 잰다. 실패하면 멈추고 어긋난 항목만 보고한다 | 품질 검증을 통과한 궤적과 특징, 학습된 모델이 있다(010-05) | 통과하면 평가셋 AUC 가 측정 조건과 함께 기록된다. 실패하면 AUC 를 기록하지 않는다(010-05) | 1) model: PredictionModel<br/>2) dataset: DataFrame<br/>3) trajs: Iterable[Trajectory] | EvaluationReport |
| ModelEvaluator.compare | 같은 분할로 여러 모델을 평가해 모델별 AUC 를 함께 기록한다. 운영에 올릴 모델은 AUC 가 아니라 곡선의 기대 손익으로 고른다 | evaluate 와 같다 | 모델별 AUC 와 측정 조건이 기록된다 | 1) models: list[PredictionModel]<br/>2) dataset: DataFrame<br/>3) trajs: Iterable[Trajectory] | list[EvaluationReport] |
| DecisionCriteriaAnalyzer.analyze | 시점마다 특징 산출 · 학습 · 평가로 성능 · 절감을 재고, 그 시점 모델의 곡선을 만들어 권장 (시점, 임계값)을 도출한다 | 학습 · 평가 절차가 준비되어 있다(010-06). trajs 는 다시 읽을 수 있는 반복 가능 객체다(saved_trajectories) | 시점별 성능 · 절감 곡선과 비용별 임계값 곡선이 산출 · 저장된다(010-06) | 1) timepoints: list[int]<br/>2) costs: list[float]<br/>3) trajs: Iterable[Trajectory] | ThresholdCurve |
| DecisionCriteriaAnalyzer.curve_for | 모델 하나의 비용별 임계값 곡선을 평가셋에서 만든다. 첫 운영 모델을 고를 때와 재학습에서 후보마다 쓴다 | dataset 이 model 의 판정 시점 · 관측 구간으로 뽑은 특징 표다 | 없음(곡선을 돌려줄 뿐 운영에 올리지 않는다) | 1) model: PredictionModel<br/>2) dataset: DataFrame<br/>3) costs: list[float] | ThresholdCurve |
| DatasetUpdater.update | since 이후 종료 기록된 운영 실행 중 라벨이 확인된 것으로 데이터를 갱신하고 재학습한다. 정책 비용에서 새 모델의 기대 손익이 이전 이상이면 곡선과 한 쌍으로 운영에 올린다 | 반복 한도 도달 여부가 확인된 신규 실행이 쌓여 있다(010-07). 운영 모델 · 곡선과 적용 중인 정책이 있다 | 갱신된 데이터셋과 구성 내역(신규 건수 · 미개입 표본 비율)이 기록된다(010-07). 새 모델이 이전 이상이면 운영 모델 교체(`set_model`) 대상이 되고 — 자동 반영 여부는 아키텍처 설계서에서 정한다 — 아니면 이전 모델이 유지되며 사유가 기록된다(SFR.MGT.002). 신규 건이 min_samples 미만이면 재학습하지 않는다 | 1) since: datetime | UpdateReport |

### SS_IC_050 IAgentMonitor

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| AgentMonitor.on_start | 감시 세션을 열고 판정 엔진이 그때의 운영 모델 · 곡선을 세션에 묶게 한다 | 운영 모델과 곡선이 설정되어 있다(DecisionEngine.set_model) | 세션이 감시 중(active) 상태로 열리고 모델 · 곡선 · 추출기가 묶인다 | 1) session_id: str<br/>2) step_limit: int<br/>3) repo: str | 없음 |
| AgentMonitor.on_step | 새 스텝이면 특징을 누적하고 처리 시간을 잰다. 미분류 비율이 한계를 넘으면 판정 불가로 마감하고, 판정 시점에 닿았고 아직 판정하지 않았으면 판정을 부른다. 휴면 세션이면 감시 중으로 되돌린다 | session_id 의 세션이 열려 있다 | 중복 스텝과 마감된 세션의 스텝은 집계되지 않는다. 그 밖에는 스텝이 누적되고 처리 시간이 기록된다 | 1) session_id: str<br/>2) step: Step | 없음 |
| AgentMonitor.on_end | 세션을 마감하고 최종 상태를 기록한다. 판정 시점 전에 끝났으면 사유를 '판정 시점 미도달'로 남긴다 | session_id 의 세션이 있다 | 세션이 마감되고 최종 상태와 사유가 기록된다(020-01). 이미 마감된 세션은 마감 사유를 바꾸지 않고 종료 상태만 기록한다 | 1) session_id: str<br/>2) exit_status: str | 없음 |
| AgentMonitor.sweep_idle | 마지막 수신 후 idle_timeout 이 지난 세션을 휴면으로 바꾼다 | 없음 | 해당 세션이 휴면(dormant)이 되고 누적 상태는 유지된다(SFR.MON.002) | 1) now: datetime | 없음 |
| MonitorSession.close | 세션을 마감하고 사유를 남긴다 | 없음 | 상태가 마감(closed)이 되고 마감 사유가 기록된다 | 1) reason: str | 없음 |

### SS_IC_060 IDecisionEngine

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| DecisionEngine.bind | 지금의 운영 모델과 곡선을 세션에 묶고, 그 모델의 학습 조건으로 세션의 추출기를 만든다 | 운영 모델과 곡선이 설정되어 있다 | session 의 model · curve · extractor 가 정해지고 이후 운영 모델이 바뀌어도 그대로다 | 1) session: MonitorSession | 없음 |
| DecisionEngine.decide | 세션이 묶은 모델 · 곡선과 지금 정책의 비용으로 STOP · CONTINUE 를 정한다. STOP 이면 미개입 표본인지 정한다 | 예측 모델과 판정 시점, 중단 임계값이 설정되어 있고 세션이 판정 불가로 마감되지 않았다(020-02). 판정 시점에 닿았고 아직 판정하지 않았다 | 결과가 기록되고(020-02) 세션의 decided 가 True 가 된다. 미개입이 아닌 STOP 이면 실행 중단이 호출되고, 미개입 STOP 이면 운영자에게 통보된다 | 1) session: MonitorSession | Decision |
| DecisionEngine.operating_pair | 지금의 운영 모델과 곡선을 돌려준다 | 운영 모델과 곡선이 설정되어 있다 | 없음 | 없음 | tuple[PredictionModel, ThresholdCurve] |
| DecisionEngine.set_model | 운영 모델과 그 곡선을 한 쌍으로 바꾸고, 정책 관리의 곡선도 바꾼다 | curve 는 model 로 만든 곡선이다(curve_for) | 판정 시점이 같으면 운영 쌍과 정책 곡선이 바뀌고(적용 중인 정책의 임계값을 새 곡선에서 다시 읽는다) True. 다르면 바뀌지 않고 False. 진행 중인 세션은 묶은 쌍 그대로다 | 1) model: PredictionModel<br/>2) curve: ThresholdCurve | bool |
| PolicyManager.preview | 비용에 대응하는 임계값 · 예상 절감 · 예상 오중단을 운영 곡선에서 읽는다 | 운영 곡선이 들어와 있다 | 없음 | 1) cost: float | CurvePoint |
| PolicyManager.apply | 곡선에서 비용에 대응하는 임계값을 읽어 정책을 만들고 저장한다 | 판정 기준 도출(010-06)이 끝나 운영 곡선이 들어와 있다(030-01) | 중단 임계값과 미개입 비율이 저장되고 이후 판정에 반영된다(030-01) | 1) cost: float<br/>2) holdout_ratio: float | 없음 |
| PolicyManager.current_policy | 적용 중인 정책을 돌려준다 | 적용된 정책이 있다 | 없음 | 없음 | StopPolicy |
| Decision.reason | 중단 사유 문자열 — 예측 확률 · 임계값 · 판정 시점 | 없음 | 없음 | 없음 | str |

### SS_IC_070 IExecutionController

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| ExecutionController.stop | 정상 중단 신호를 사유와 함께 보내고, 실패하면 대체 종료, 그래도 안 되면 실패 기록 · 운영자 통보. 자연 종료가 먼저면 절감 0 | 020-02 에서 STOP 으로 판정되었고 미개입 표본이 아니다(020-03) | 실행이 종료되었거나 종료 실패가 기록되고 운영자에게 통보되었다. 중단 시각 · 중단 시점 스텝 수 · 예상 미사용 스텝이 기록된다(020-03). 중단 · 중단 실패면 세션이 그 사유로 마감된다 | 1) session: MonitorSession<br/>2) decision: Decision | bool — 중단 신호 또는 대체 종료로 멈췄는지 |

### SS_IC_080 HarnessAdapter

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| HarnessAdapter.subscribe | 실행 시작 · 스텝 · 종료 사건을 감시자에게 전달하도록 등록한다 | 대상 에이전트의 실행 정보를 수신할 수 있도록 연동 지점이 연결되어 있다(020-01) | 이후 사건이 monitor 의 on_start · on_step · on_end 로 전달된다 | 1) monitor: AgentMonitor | 없음 |
| HarnessAdapter.send_stop | 프레임워크가 정의한 정상 중단 신호를 사유와 함께 보낸다 | 세션 실행이 연결되어 있다 | 결과에 따라 실행이 멈추거나 그대로다 | 1) session_id: str<br/>2) reason: str | str — 중단됨 · 이미 종료 · 실패 |
| HarnessAdapter.force_stop | 대체 종료 수단. 방식과 작업 공간 부작용은 인터페이스 설계서에서 정한다 | send_stop 이 실패했다 | 성공하면 실행이 종료된다 | 1) session_id: str | bool |

### SS_IC_090 IHistoryManager

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| HistoryManager.record_decision | 판정 결과와 근거, 미개입 표본 여부와 비율을 기록한다 | 감시 세션이 있고 판정이 일어났다(020-04) | 실행 기록에 확률 · 임계값 · 판정 시점 · 기여 특징 · 미개입 여부 · 비율이 저장된다 | 1) decision: Decision | 없음 |
| HistoryManager.record_stop | 중단 시각 · 중단 시점 스텝 수 · 예상 미사용 스텝으로 절감 효과를 기록한다 | 중단이 시도되었다 | 절감 스텝이 기록된다(020-04). natural_end 면 절감 0, 중단 여부 False — 학습 대상에 남는다 | 1) session: MonitorSession<br/>2) natural_end: bool | 없음 |
| HistoryManager.record_stop_failure | 중단 실패 상태와 원인을 기록하고 비정상 종료로 표시한다 | 대체 종료까지 실패했다 | 원인이 기록되고 마감 사유 '중단 실패'로 학습 대상에서 빠진다 | 1) session: MonitorSession<br/>2) cause: str | 없음 |
| HistoryManager.record_end | 종료 상태 · 마감 사유 · 종료 시각을 기록하고, 민감정보를 지운 수신 스텝을 한도 · 저장소와 함께 궤적으로 저장한다 | 감시 세션이 있고 종료 또는 중단이 일어났다 | 실행별 이력과 궤적이 저장된다(020-04). 같은 세션에 다시 부르면 종료 상태와 궤적만 고치고 마감 사유는 그대로다 | 1) session: MonitorSession<br/>2) exit_status: str | 없음 |
| HistoryManager.list_runs | 조건에 맞는 실행 목록을 돌려준다 | 감시 이력이 기록되어 있다(030-02) | 없음 | 1) filter: dict | list[RunRecord] |
| HistoryManager.run_detail | 실행 하나의 판정 이력과 근거를 돌려준다 | run_id 의 기록이 있다 | 없음 | 1) run_id: str | RunRecord |
| HistoryManager.load_trajectory | 운영 중 저장한 궤적을 돌려준다 — 재학습 입력 | run_id 의 궤적이 저장되어 있다 | 없음 | 1) run_id: str | Trajectory |
| HistoryManager.stats | 전체 실행 수 · 중단 실행 수 · 절감 스텝(추정값)을 집계한다 | 감시 이력이 쌓여 있다(030-03) | 없음 | 없음 | dict[str, float] |
| RunRecord.label_available | 반복 한도 도달 여부를 알 수 있는지 — 중단 · 판정 불가 · 비정상 종료는 False | 없음 | 없음 | 없음 | bool |

### SS_IC_100 IOperationDashboard

| 오퍼레이션명 | 오퍼레이션 개요 | 사전조건 | 사후조건 | 파라미터 | 반환값 |
|---|---|---|---|---|---|
| OperationDashboard.open_policy | 정책 설정 화면을 연다 | 없음 | 화면이 표시된다 | 없음 | 없음 |
| OperationDashboard.preview_policy | 입력한 비용의 임계값 · 예상 절감 · 예상 오중단을 보여 준다. 미개입 비율을 0으로 둘 때의 트레이드오프도 보인다 | 운영 곡선이 들어와 있다 | 없음 | 1) cost: float | CurvePoint |
| OperationDashboard.apply_policy | 운영자가 적용을 고르면 정책을 저장한다 | 운영 곡선이 들어와 있다(030-01) | 임계값과 미개입 비율이 저장되고 이후 판정에 반영된다(030-01) | 1) cost: float<br/>2) holdout_ratio: float | 없음 |
| OperationDashboard.show_runs | 실행별 상태 · 확률 · 중단 여부 · 종료 상태 · 종료 사유 목록을 보여 준다 | 감시 이력이 기록되어 있다(030-02) | 조회 결과가 화면에 표시된다(030-02) | 1) filter: dict | list[RunRecord] |
| OperationDashboard.show_run | 판정 이력과 기여 특징 상위 2~3개를 보여 준다. 판정이 없으면 마감 사유를 보여 준다 | run_id 의 기록이 있다 | 조회 결과가 화면에 표시된다 | 1) run_id: str | RunRecord |
| OperationDashboard.show_stats | 전체 · 중단 실행 수와 절감 스텝. 평가 데이터 대상이면 정상 실행 오중단 수를 더한다 | 감시 이력이 쌓여 있다(030-03) | 운영 통계가 화면에 표시된다(030-03) | 1) eval_data: bool = False | dict[str, float] |
| OperationDashboard.notify | 운영자에게 알린다 — 미개입 STOP 판정, 중단 실패 | 없음 | 모든 화면 머리 영역의 알림 영역에 표시된다(사용자 인터페이스 설계서 1.1 `areaNotice`, 유스케이스 020-03 종료조건 "운영자에게 통보") | 1) message: str | 없음 |
