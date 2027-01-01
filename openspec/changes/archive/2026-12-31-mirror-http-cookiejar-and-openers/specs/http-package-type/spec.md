## ADDED Requirements

### Requirement: Http.cookiejar keeps the cookies of requests
`Http.cookiejar` SHALL answer every name of `http.cookiejar.__all__`. A jar
SHALL be a collection of cookies, SHALL keep and send back what its policy
allows, and SHALL ask the program's class what it overrides. `Http.cookiejar`
SHALL refuse to be instantiated.

#### Scenario: A cookie sent back
- **WHEN** a server sets `theme=dark` and a program opens the page twice with an opener of `HTTPCookieProcessor(jar)`
- **THEN** the second request carries `Cookie: theme=dark`, and `jar.len()` answers `1`

#### Scenario: A file of another format
- **WHEN** a program loads into an `LWPCookieJar` a file that is not one
- **THEN** a `Http.cookiejar.LoadError` is raised reading `… does not look like a Set-Cookie3 (LWP) format file`

#### Scenario: What is no policy
- **WHEN** a program runs `Http.cookiejar.CookieJar(3)`
- **THEN** a `TypeError` is raised reading `#CookieJar's policy must be a CookiePolicy, got an int`
