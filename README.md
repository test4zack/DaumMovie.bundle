[다음영화](http://movie.daum.net)에서 영화/드라마 정보를 가져오는 Plex용 Metadata Agent입니다.

[드라마를 위한 Metadata Agent](https://github.com/hojel/DaumMovieTv.bundle)가 따로 있었으나 통합됨.

Plex Media Server에 설치
==============

1. ZIP을 풀고 `Contents/Info.plist`가 바로 아래에 있는 `DaumMovie.bundle` 폴더를 Plex 데이터 폴더의 `Plug-ins`에 복사합니다. macOS의 기본 경로는 `~/Library/Application Support/Plex Media Server/Plug-ins/DaumMovie.bundle`입니다.
2. 기존 방식의 에이전트를 지원하는 서버에서 **레거시 에이전트 허용**을 켭니다. Plex Media Server를 재시작한 뒤 TV 프로그램 라이브러리의 스캐너를 `Plex Series Scanner`, 에이전트를 `Daum Movie`, 언어를 한국어로 선택합니다.
3. 라이브러리 파일 스캔을 실행합니다. 기존에 잘못 연결된 작품은 일치 항목 수정에서 후보를 확인합니다. 파일을 개명하면 스캔으로 경로 변경을 반영합니다.

에이전트는 Plex가 전달한 제목·연도·경로를 읽어 다음에서 검색합니다. 검색에 필요한 코드는 번들에 포함되어 있습니다. 검색 중 원본 파일을 바꾸지 않습니다. Plex의 미디어 분석기는 영상 내부 속성을 확인하며 파일명에 기록한 해상도는 검색에 쓰이지 않습니다.

국내 드라마 파일명
==============

Plex Series Scanner와 Daum Movie 에이전트에서 쓰는 기본 형식입니다. 연도별로 보관하면 연도 폴더를 각각 같은 TV 라이브러리의 위치로 등록합니다.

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
