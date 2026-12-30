[다음영화](http://movie.daum.net)에서 영화/드라마 정보를 가져오는 Plex용 Metadata Agent입니다.

[드라마를 위한 Metadata Agent](https://github.com/hojel/DaumMovieTv.bundle)가 따로 있었으나 통합됨.

Plex Media Server에 설치
==============

1. ZIP을 풀고 `Contents/Info.plist`가 바로 아래에 있는 `DaumMovie.bundle` 폴더를 Plex 데이터 폴더의 `Plug-ins`에 복사합니다. macOS의 기본 경로는 `~/Library/Application Support/Plex Media Server/Plug-ins/DaumMovie.bundle`입니다.
2. 기존 방식의 에이전트를 지원하는 서버에서 **레거시 에이전트 허용**을 켭니다. Plex Media Server를 재시작한 뒤 TV 프로그램 라이브러리의 스캐너를 `Plex Series Scanner`, 에이전트를 `Daum + TMDB`, 언어를 한국어로 선택합니다.
3. 라이브러리 파일 스캔을 실행합니다. 기존에 잘못 연결된 작품은 일치 항목 수정에서 후보를 확인합니다. 파일을 개명하면 스캔으로 경로 변경을 반영합니다.

에이전트는 Plex가 전달한 제목·연도·경로를 읽어 다음에서 검색합니다. 검색에 필요한 코드는 번들에 포함되어 있습니다. 검색 중 원본 파일을 바꾸지 않습니다. Plex의 미디어 분석기는 영상 내부 속성을 확인하며 파일명에 기록한 해상도는 검색에 쓰이지 않습니다.

국내 드라마 파일명
==============

Plex Series Scanner와 Daum + TMDB 에이전트에서 쓰는 기본 형식입니다. 연도별로 보관하면 연도 폴더를 각각 같은 TV 라이브러리의 위치로 등록합니다.

```text
2018/
  슈츠 (2018) {platform-KBS2}/
    Season 01/
      슈츠 (2018) {platform-KBS2} - S01E01 [720p].mp4
      슈츠 (2018) {platform-KBS2} - S01E02 - 회차 제목 [720p H.264 AAC 2.0].mp4
```

- 작품명 뒤 괄호에 첫 방송·공개 연도를 적습니다. 연도를 넘겨 끝난 시리즈도 첫 방영 연도를 씁니다.
- 선택 사항인 `{platform-KBS2}`에는 최초 방송사나 공개 플랫폼을 적습니다. 다음 검색어에 추가되는 힌트입니다.
- 폴더와 파일에 같은 작품명·연도·태그를 적으면 파일 이동 후에도 에이전트가 식별 정보를 읽을 수 있습니다. 작품 폴더, 파일명, Plex가 전달한 제목 순으로 각 값을 읽습니다. `Season 01`, `S01`, `Specials` 아래에서도 작품 폴더를 확인합니다.
- 파일명에서 첫 구분자 뒤에 `S01E01`을 쓰고, 선택 사항인 회차 제목은 그 뒤에 씁니다. 특별편은 `S00E01`로 표시합니다.
- 새 파일명에는 대괄호 안에 해상도를 적습니다. 영상 코덱, 음성 코덱, 채널 구성은 선택 사항입니다. 출처 표기는 생략합니다. 기존 파일은 해상도 표기 없이도 검색할 수 있습니다.
- [Plex의 TV 파일명 규칙](https://support.plex.tv/articles/naming-and-organizing-your-tv-show-files/)을 따르며 `{platform-…}`과 `{daum-…}`은 이 에이전트가 해석하는 확장 태그입니다.

### 작품명에 콜론이 들어갈 때

파일명에서 제목의 콜론은 쉼표로 적습니다. 예를 들어 `봉순이, 사랑하면 죽는 여자 (2016) - S01E01 [720p].mp4`입니다. 에이전트는 쉼표를 포함한 원제 그대로 TV 검색부터 시도합니다. 원래 쉼표가 들어간 `킬미, 힐미`나 약어에 마침표가 들어간 `Mr. 플랑크톤`은 기존 표기를 유지합니다.

연도가 있고 TV 후보가 없을 때만 부제 앞의 첫 쉼표와 공백을 콜론과 공백으로 바꾸어 다음 영화 카드도 검색합니다. 제목의 공백과 구두점을 정리한 값이 일치할 때만 웹드라마의 제목, 줄거리, 포스터를 가져옵니다. 다음 영화 카드에 연도가 없으면 파일의 연도를 따릅니다. 작품 카드에서 제공하지 않는 회차 정보는 비어 있을 수 있습니다.

### 동명 작품이 잘못 연결될 때

기본적으로 다음 ID를 생략합니다. 플랫폼이 있으면 작품명과 플랫폼을 함께 검색하고, 이후 작품명, 작품명과 연도 순으로 후보를 찾습니다. 제목과 연도가 일치하면 검색을 마칩니다.

특정 다음 작품을 직접 지정해야 할 때만 `슈츠 (2018) {platform-KBS2} {daum-81175}`처럼 다음 TV 상세 링크의 숫자 ID를 추가합니다. 파일명에도 같은 태그를 시즌·회차 앞에 둡니다.

1. 유효한 `{daum-숫자}`가 있으면 해당 ID의 상세 페이지부터 조회합니다.
2. 요청한 ID의 작품을 찾으면 그 결과를 사용합니다. 제목과 연도가 모두 다르면 로그에 남깁니다. ID만으로 실제 영상의 정체를 확인할 수 없으므로 잘못 연결되면 태그를 제거하거나 수정하세요.
3. 응답이 없거나 요청 ID가 확인되지 않으면 일반 검색을 수행합니다. 다른 서비스의 ID는 다음 ID로 사용하지 않습니다.

자동 검색에서는 첫 방영 연도가 명확히 다른 후보를 제외합니다. 연도가 다른 동명 작품도 수동 검색에서는 볼 수 있습니다. 예를 들어 `미라클 (2022)`의 유일한 후보가 2004년작이면 자동 연결을 건너뜁니다.

### 검증 방법

- `python3 -B tests/test_tv_matching.py`로 파일명 파싱, 우선순위, 검색 실패 시 재시도를 확인합니다. 이 명령은 개발용입니다.
- 기존 매칭 이력을 배제하려면 새 테스트 라이브러리에 같은 드라마를 ID 없이 등록하고, 다른 테스트 라이브러리에서 같은 이름에 다음 ID만 더해 등록합니다. 양쪽의 검색 후보와 최종 작품 ID를 비교합니다. 한쪽에는 잘못된 ID도 넣어 봅니다. 유효하지만 다른 작품의 ID는 그 작품으로 연결되고, 없는 ID는 제목 검색으로 복구됩니다.
- 작품 ID 연결, 작품 줄거리·포스터 저장, 개별 회차 정보 저장은 각각 확인합니다. 다음 검색 페이지나 방송사 회차 페이지가 바뀌면 일부 정보가 비어 있을 수 있습니다.

HTTP 요청별 쿠키 처리
==============

에이전트는 다음·TMDB·방송사 페이지, 출연진·회차, 포스터·썸네일을 읽을 때 **각 HTTP 호출이 끝날 때마다** `HTTP.ClearCookies()`를 실행합니다. 성공, 오류, 타임아웃 모두 정리 대상입니다. 이미지 요청도 즉시 실행해서 정리 후 지연 요청이 쿠키를 다시 저장하는 일을 막습니다. 작품 검색 및 갱신을 마칠 때 한 번 더 정리합니다.

설치된 Plex 프레임워크의 `HTTP.Request()`에는 응답의 `Set-Cookie` 저장을 끄는 옵션이 없습니다. 요청에 빈 `Cookie` 헤더를 보내도 응답 쿠키는 저장될 수 있습니다. 여러 작업이 같은 쿠키 파일을 동시에 삭제하지 않도록 정리할 때만 잠금을 사용합니다. 메모리에서 쿠키를 비운 뒤 파일이 이미 사라진 경우는 정리 완료로 처리하고, 그 밖의 삭제 오류는 경고로 기록합니다.

HTTP 클라이언트가 한 요청 안에서 따라가는 리디렉션은 같은 호출로 처리합니다. 다음 출연진 더보기의 `uvkey`처럼 페이지에서 읽어 직접 지정하는 헤더와 TMDB의 인증 헤더는 유지합니다. 서버의 Plex 계정·TMDB 설정·작품 매칭 ID는 삭제하지 않습니다.

로컬 재현 테스트에서 Plex 내부 요청의 쿠키 헤더 값이 4,096바이트일 때 성공하고 4,097바이트일 때 HTTP 400이 발생했습니다. 에이전트가 외부 쿠키를 계속 넘겨주면 미디어 서버가 이후 상세 갱신 요청을 거부할 수 있습니다. 검색 속도와 독립적인 문제입니다.

기존에 갱신이 중단됐다면 새 번들을 적용한 뒤 재생 중인 사용자가 없는 시점에 Plex Media Server를 정상 재시작합니다. 문제가 있는 라이브러리의 **⋯ → 라이브러리 관리 → 모든 메타데이터 새로 고침**을 실행해 누락된 정보를 다시 수집합니다. 영상과 라이브러리를 삭제할 필요가 없습니다.

다음 요청 속도
==============

Plex Web에서 **설정 → 서버 → 에이전트 → TV 프로그램 → Daum + TMDB → 톱니바퀴**를 열고 **다음 초당 요청 수**를 지정합니다. 영화와 드라마가 같은 요청 간격을 공유합니다.

| 설정값 | 다음 요청 시작 간격 |
| --- | --- |
| `10` (기본) | 0.1초 |
| `20` | 0.05초 |
| `2` | 0.5초 |
| `0.5` | 2초 |
| `0` | 간격 제한 해제 |

양수는 소수를 포함해 상한 없이 지정할 수 있습니다. 빈칸·음수·숫자로 해석할 수 없는 값은 기본값인 초당 10건으로 처리합니다. 다음 검색·상세·출연진·회차와 번들이 직접 내려받는 다음 포스터에 적용합니다. TMDB와 방송사 사이트는 별도로 처리합니다.

0으로 설정하면 번들이 별도의 대기나 공통 잠금을 걸지 않으며 Plex가 병렬 처리 개수를 결정합니다. 양수일 때만 같은 에이전트 프로세스의 작업들이 요청 간격을 공유합니다. 응답 지연에 따라 실제 처리량은 낮아질 수 있습니다. 차단 안내나 HTTP 403·429·503 응답이 오면 간격 설정과 별도로 최소 15분 동안 다음 요청을 보류합니다. 서버가 더 긴 대기 시간을 초 단위로 지정하면 해당 시간을 따릅니다.

TMDB 한국어 보조 검색 (선택)
==============

이 설정은 드라마 라이브러리에 적용됩니다. 비워 두면 다음 에이전트만 사용합니다. 다음에서 일치하는 작품을 먼저 찾고, 적합한 후보가 없으면 TMDB에서 같은 제목과 첫 방영 연도의 작품을 찾습니다. 같은 조건의 후보가 여러 개면 자동 선택을 보류합니다.

1. [TMDB 계정 설정 → API](https://www.themoviedb.org/settings/api)에서 본인 프로젝트의 용도에 맞는 API를 신청합니다. [비상업적 사용과 출처 표시 요건](https://developer.themoviedb.org/docs/faq)을 확인하세요.
2. Plex Web의 **설정 → 서버 → 에이전트 → TV 프로그램 → Daum + TMDB**에서 톱니바퀴를 엽니다.
3. **TMDB API Read Access Token**에 [읽기 액세스 토큰](https://developer.themoviedb.org/docs/authentication-application)을 붙여 넣고 저장합니다. 짧은 API Key나 계정 비밀번호는 이 입력란에 쓰지 않습니다. 인증 정보는 Plex 서버에만 입력하세요. 화면에서는 가려지지만 Plex 환경설정 XML에 평문으로 저장됩니다.
4. 미연결 작품에는 일치 항목 수정을, 기존 작품에는 필요한 작품만 메타데이터 새로 고침을 실행합니다. 한국어 줄거리와 포스터가 없는 경우 보완합니다. 회차는 시즌과 회차 번호가 맞는 로컬 영상만 처리하며 다음에서 이미 얻은 정보를 유지합니다.

### 다음을 다시 확인하는 시점

**TMDB 연결 작품의 다음 자동 재검색 간격(일)**의 기본값은 **7일**입니다. 1·3·7·14·30일 중 선택할 수 있습니다. 서버 설정에 표시되는 단위는 일입니다.

- 새 회차 추가 등으로 에이전트가 호출되면 마지막 확인 후 설정한 기간이 지났는지 검사합니다. 별도 예약 작업을 실행하지 않습니다. 완결작은 직접 메타데이터를 새로 고쳐 확인할 수 있습니다.
- 작품별로 다음 ID와 조회 시각을 Plex에 저장합니다. 기간 중에도 이미 확인한 다음 ID로 내용을 가져오고, 회차 정보는 계속 보완합니다. 수동 강제 새로 고침은 간격에 관계없이 즉시 검색합니다.
- 처음 TMDB로 등록했어도 정규화한 제목과 첫 방영 연도가 모두 맞는 다음 후보가 하나이면 다음의 정보를 우선합니다. Plex의 기존 GUID는 유지합니다. 동점이거나 일시적으로 정보를 읽지 못하면 확인된 연결을 보존합니다.
- 기존 다음 작품을 TMDB로 보완할 때는 첫 방영 연도와 작품명이 일치해야 합니다. 다음 작품이 여러 시즌으로 나뉘거나 회차 번호가 날짜 형식이면 서로 다른 회차가 섞이지 않도록 보완을 건너뜁니다.

개발용 검증 명령은 `python3 -B -m unittest discover -s tests`입니다. 테스트는 네트워크나 실제 토큰을 사용하지 않습니다.

[![TMDB](https://www.themoviedb.org/assets/v4/logos/v2/blue_short-8e7b30f73a4020692ccca9c88bafe5dcb6f8a62a4c6bc55cd9ba82bb2cd95f6c.svg)](https://www.themoviedb.org/)

This product uses the TMDB API but is not endorsed or certified by TMDB.

TheTVDB v4 키 신청 (개발자용)
==============

다음과 TMDB 조합에 TheTVDB 키는 필요 없습니다. 기존 TVDB ID 덮어쓰기 옵션은 자막 연동을 위한 ID 변환입니다. 아래 절차는 TheTVDB 보조 검색을 개발할 때 사용합니다. 현재 번들에는 v4 인증 입력란이 없습니다.

1. [TheTVDB에 로그인](https://thetvdb.com/auth/login)하고 계정 메뉴에서 **Dashboard → Account → API Keys**를 엽니다.
2. **Developers → Create a v4 API Key**를 선택합니다. 메뉴가 다르면 [공식 신청 페이지](https://thetvdb.com/api-information/signup)를 엽니다.
3. 프로젝트명, 연락처, 수익 구간, 사용 목적, 예상 이용자와 출처 표시 방법을 실제 용도에 맞게 작성합니다. 개인 포크를 개발 중이면 비상업적 개인 테스트와 공개 배포 계획을 구분해 설명합니다.
4. [라이선스 조건](https://thetvdb.com/api-information)을 확인합니다. **End-User Subscriptions**는 프로젝트 키와 사용자별 구독 PIN을 함께 사용합니다. **Negotiated Contract**는 승인 후 계약 조건에 따라 사용합니다. [프로젝트 키 신청 화면](https://thetvdb.com/api-information/signup)에서 실제 프로젝트 연 매출이 5만 달러 미만이면 **Less than $50k per year**를 선택합니다. 무료 등급에는 출처 표시 의무가 있습니다. 프로젝트용 무료 등급과 구독자 PIN 발급은 별개입니다.
5. 신청 후 **API Keys**에서 승인 상태를 확인합니다. 키와 PIN은 공개 저장소, 로그, 이슈, 스크린샷에 넣지 마세요.

[공식 v4 키 발급 지침](https://support.thetvdb.com/kb/faq.php?id=81)에 따르면 프로젝트 운영자가 키를 신청합니다. 기존 번들을 설치해서 쓰는 일반 사용자에게는 프로젝트 키를 개별 발급하지 않습니다.

설정
==============

1. 영화 ID 덮어쓰기
   - _None_: 다음영화 ID를 유지
   - _IMDB_: [IMDB](http://www.imdb.com) ID를 대신 넘겨줌. OpenSubtitles Agent와 연결에 필요.
2. 드라마 ID 덮어쓰기
   - _None_: 다음영화 ID를 유지
   - _TVDB_: [TVDB](http://www.thetvdb.com) ID를 대신 넘겨줌. OpenSubtitles Agent와 연결에 필요.
3. MPAA 영화 등급 사용
   - [x] 미국영화협회(MPAA) 등급으로 변경해서 표시 (G, PG, PG-13, R, NC-17)
   - [ ] 영상물등급위원회(KMRB) 등급 사용 (A, 12, 15, R, X) (default). [KMRB 등급 아이콘](https://www.dropbox.com/s/kbk4f0t7u6dpjoo/pms-content-rating-icons-kr.zip?dl=0)을 PLEX 어플리케이션 내에 설치하면 영화 등급이 아이콘으로 표시된다.
4. 영화/드라마 제목을 초성 기준으로 색인
   - [x] 초성 기준으로 색인 (ㄱㄴㄷ...ㅎ) (default)
   - [ ] 음절 기준으로 색인 (가각간...힣)
5. 이미지를 https로 다운로드
   - [x] https 사용
   - [ ] http 사용 (default)

## KMRB 등급 아이콘 설치 위치
OS | 설치 위치
---|---
macOS | `/Applications/Plex Media Server.app/Contents/Resources/Plug-ins-*********/Media-Flags.bundle/Contents/Resources/Content Rating`
QNAP | `/share/CACHEDEV1_DATA/.qpkg/PlexMediaServer/Resources/Plug-ins-*********/Media-Flags.bundle/Contents/Resources/Content Rating`
Synology | `/volume2/@appstore/Plex Media Server/Resources/Plug-ins-*********/Media-Flags.bundle/Contents/Resources/Content Rating`

OpenSubtitles과의 연결
==============

1. Plex Plug-in folder에서 OpenSubtitles.bundle 을 찾는다.
2. Contents/Code/__init__.py 를 다음과 같이 수정한다.

    \- contributes_to = ['com.plexapp.agents.imdb']  
    \+ contributes_to = ['com.plexapp.agents.imdb', 'com.plexapp.agents.daum_movie']  

    \- contributes_to = ['com.plexapp.agents.thetvdb']  
    \+ contributes_to = ['com.plexapp.agents.thetvdb', 'com.plexapp.agents.daum_movie']  

3. DaumMovie.bundle의 설정에서 영화 ID 덮어쓰기로 _IMDB_, 드라마 ID 덮어쓰기로 _TVDB_를 각각 선택한다.

FanartTV.bundle 에도 사용가능하다.
