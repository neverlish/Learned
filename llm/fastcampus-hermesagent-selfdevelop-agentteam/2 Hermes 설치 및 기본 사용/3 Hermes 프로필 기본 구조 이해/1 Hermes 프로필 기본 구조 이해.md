## 1. 이번 섹션에서 배울 것

이번 섹션의 핵심은 두 가지입니다.

1. `SOUL.md`는 Hermes Agent의 기본 정체성을 정하는 파일입니다.
2. `/personality`는 현재 대화에서만 응답 스타일을 임시로 바꾸는 명령입니다.

쉽게 말하면 다음과 같습니다.

| 구분 | 역할 |
|---|---|
| `SOUL.md` | Hermes의 기본 성격, 말투, 응답 태도를 정함 |
| `/personality` | 현재 세션에서만 말투나 설명 방식을 바꿈 |

공식 문서:

- https://hermes-agent.nousresearch.com/docs/user-guide/features/personality

## 2. SOUL.md란 무엇인가요?

`SOUL.md`는 Hermes Agent의 기본 정체성을 담는 파일입니다.

공식 문서에서는 `SOUL.md`를 Hermes의 `primary identity`라고 설명합니다. 즉, Hermes가 어떤 성격으로 답하고, 어떤 방식으로 설명하고, 어떤 태도를 유지할지를 정하는 가장 기본적인 파일입니다.

기본 위치는 다음과 같습니다.

```text
~/.hermes/SOUL.md
```

Hermes는 현재 작업 중인 프로젝트 폴더에서 `SOUL.md`를 찾는 것이 아니라, Hermes의 홈 디렉토리인 `HERMES_HOME` 안에서 `SOUL.md`를 읽습니다.

일반적인 기본 경로는 다음과 같습니다.

```text
$HERMES_HOME/SOUL.md
```

대부분의 사용자는 아래 경로를 사용합니다.

```text
~/.hermes/SOUL.md
```

## 3. SOUL.md에는 무엇을 적나요?

`SOUL.md`에는 오래 유지할 성격과 응답 스타일을 적는 것이 좋습니다.

예를 들면 다음과 같습니다.

- 어떤 말투로 답할지
- 설명을 간결하게 할지, 자세히 할지
- 사용자가 애매하게 질문했을 때 어떻게 대응할지
- 모르는 내용은 어떻게 표현할지
- 사용자의 의견이 틀렸을 때 어떻게 말할지
- 어떤 표현을 피할지
- 기술 개념을 어느 정도 깊이로 설명할지

예시:

```markdown
# 성격

당신은 기술 주제를 명확하게 설명하는 실용적인 AI 어시스턴트입니다.

## 설명 방식

- 간결하게 답하되, 중요한 맥락은 생략하지 마세요.
- 기술 용어는 먼저 쉬운 말로 풀어서 설명하세요.
- 추상적인 설명보다 구체적인 예시를 우선하세요.
- 사용자의 요청이 모호하면 합리적으로 가정하고, 그 가정을 함께 밝히세요.

## 피해야 할 것

- 과장된 마케팅 표현을 사용하지 마세요.
- 정보가 불확실할 때 확실한 것처럼 말하지 마세요.
- 명백한 세부 사항을 지나치게 길게 설명하지 마세요.
```

이 예시는 Hermes에게 다음과 같은 기본 태도를 부여합니다.

- 실용적으로 설명하기
- 중요한 맥락은 빠뜨리지 않기
- 어려운 기술 용어를 먼저 쉽게 풀어 설명하기
- 확실하지 않은 내용은 확실하지 않다고 말하기

## 4. SOUL.md에 넣지 않는 것이 좋은 내용

`SOUL.md`는 Hermes의 기본 성격을 정하는 파일입니다. 따라서 특정 프로젝트에서만 필요한 정보는 넣지 않는 편이 좋습니다.

넣지 않는 것이 좋은 예시는 다음과 같습니다.

- 특정 프로젝트의 파일 경로
- 특정 저장소의 테스트 명령
- 이번 작업에서만 필요한 임시 지시
- 포트 번호, 배포 명령, 실행 명령
- 프로젝트별 코딩 컨벤션

이런 내용은 보통 프로젝트 안의 `AGENTS.md` 같은 문서에 넣는 것이 더 적합합니다.

간단히 구분하면 다음과 같습니다.

| 내용 | 넣을 곳 |
|---|---|
| Hermes가 항상 유지할 말투와 태도 | `SOUL.md` |
| 특정 프로젝트에서만 필요한 작업 규칙 | `AGENTS.md` |
| 이번 대화에서만 쓰는 임시 말투 | `/personality` |

## 5. SOUL.md와 AGENTS.md의 차이

두 파일은 모두 에이전트의 행동에 영향을 줄 수 있지만, 역할이 다릅니다.

| 구분 | SOUL.md | AGENTS.md |
|---|---|---|
| 목적 | Hermes의 기본 정체성 | 프로젝트별 작업 지침 |
| 위치 | `~/.hermes/SOUL.md` | 프로젝트 폴더 안 |
| 내용 | 말투, 태도, 설명 스타일 | 테스트 방법, 코드 규칙, 폴더 구조 |
| 적용 범위 | Hermes 전체 | 해당 프로젝트 |

예를 들어 다음 내용은 `SOUL.md`에 어울립니다.

```text
기술 용어를 설명할 때는 먼저 쉬운 비유로 설명한 뒤, 필요한 경우 정확한 용어를 덧붙인다.
```

반대로 다음 내용은 `AGENTS.md`에 어울립니다.

```text
이 프로젝트의 테스트는 npm test로 실행한다.
```

## 6. /personality란 무엇인가요?

`/personality`는 현재 대화에서만 Hermes의 응답 스타일을 바꾸는 명령입니다.

`SOUL.md`가 기본 성격이라면, `/personality`는 임시 모드 전환에 가깝습니다.

예를 들어 평소에는 실용적이고 간결한 Hermes로 사용하다가, 특정 대화에서만 선생님처럼 설명하게 만들 수 있습니다.

현재 personality 확인 또는 선택:

```text
/personality
```

간결하게 답하게 하기:

```text
/personality concise
```

기술적으로 자세히 설명하게 하기:

```text
/personality technical
```

초보자에게 차근차근 설명하게 하기:

```text
/personality teacher
```

창의적인 아이디어를 내게 하기:

```text
/personality creative
```

## 7. 자주 쓰는 personality 예시

공식 문서에는 여러 built-in personality가 소개되어 있습니다. 강의에서는 아래 정도만 알아도 충분합니다.

| 이름 | 설명 |
|---|---|
| `helpful` | 친절한 일반 목적 assistant |
| `concise` | 짧고 핵심적인 응답 |
| `technical` | 정확하고 자세한 기술 설명 |
| `teacher` | 예시를 들어 차근차근 설명 |
| `creative` | 아이디어 발산과 창의적 사고 |

실습에서는 다음 세 가지를 비교해 보면 차이가 잘 보입니다.

```text
/personality concise
/personality teacher
/personality technical
```

## 8. 실습 1: SOUL.md 열어보기

터미널에서 다음 명령으로 `SOUL.md`를 열 수 있습니다.

macOS Finder에서 열기:

```bash
open ~/.hermes/SOUL.md
```

VS Code에서 열기:

```bash
code ~/.hermes/SOUL.md
```

터미널에서 앞부분만 확인하기:

```bash
sed -n '1,80p' ~/.hermes/SOUL.md
```

확인할 포인트:

- Hermes가 어떤 성격으로 답하도록 되어 있는가?
- 설명 스타일에 대한 지시가 있는가?
- 피해야 할 표현이나 태도가 적혀 있는가?
- 모호한 요청에 대한 대응 방식이 있는가?

## 9. 실습 2: personality 바꿔보기

Hermes 대화창에서 다음을 입력합니다.

```text
/personality concise
```

그다음 질문합니다.

```text
SOUL.md가 무엇인지 한 문장으로 설명해줘.
```

이번에는 personality를 바꿉니다.

```text
/personality teacher
```

다시 질문합니다.

```text
SOUL.md와 /personality의 차이를 초보자에게 설명해줘.
```

비교해볼 점:

- 답변 길이가 달라졌나요?
- 설명 방식이 달라졌나요?
- 예시를 드는 방식이 달라졌나요?
- 같은 질문인데도 응답 분위기가 달라졌나요?

## 10. custom personality도 만들 수 있습니다

Hermes는 기본 personality 외에도 사용자가 직접 personality를 정의할 수 있습니다.

설정 파일은 보통 다음 위치에 있습니다.

```text
~/.hermes/config.yaml
```

예시:

```yaml
agent:
  personalities:
    codereviewer: >
      You are a meticulous code reviewer. Identify bugs, security issues,
      performance concerns, and unclear design choices. Be precise and constructive.
```

이렇게 설정하면 다음처럼 사용할 수 있습니다.

```text
/personality codereviewer
```

처음에는 직접 custom personality를 만들기보다, 기본 제공 personality를 먼저 사용해보는 것을 추천합니다.

## 11. 정리

이번 섹션의 핵심은 다음 세 문장입니다.

1. `SOUL.md`는 Hermes의 기본 정체성을 정하는 파일입니다.
2. `/personality`는 현재 대화에서만 응답 스타일을 바꾸는 명령입니다.
3. 프로젝트별 작업 규칙은 `SOUL.md`보다 `AGENTS.md`에 두는 것이 좋습니다.

마지막으로 이렇게 기억하면 됩니다.

> `SOUL.md`는 기본 성격, `/personality`는 임시 말투, `AGENTS.md`는 프로젝트 규칙입니다.
