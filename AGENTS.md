# AGENTS.md

## Cursor Cloud specific instructions

### Project overview
This is a personal Java practice repository ("Test" Eclipse project) containing standalone algorithm exercises and a few utility classes. There is no build tool (no Maven, Gradle, or Ant), no test framework, no web server, and no deployable service. Each `.java` file with a `main()` method is independently runnable.

### Dependencies
Dependency JARs are stored in `lib/`:
- `gson-2.7.jar` — used by `PropertyInsertScript.java`
- `lombok-1.18.30.jar` — needed for `PropertyJson.java` (`@Data` annotation)
- `lombok-1.16.4.jar` — original version from `.classpath`, incompatible with JDK 21

### Compiling
Most files (those not using Lombok annotations):
```
javac -proc:none -cp "lib/*" -d bin -sourcepath src src/path/to/File.java
```

Lombok-dependent files (`src/com/san/mkeiteasy/`):
```
javac -cp "lib/gson-2.7.jar:lib/lombok-1.18.30.jar" -d bin -sourcepath src src/com/san/mkeiteasy/*.java
```

Compile all non-Lombok files at once:
```
find src -name "*.java" ! -path "*/mkeiteasy/*" | xargs javac -proc:none -cp "lib/*" -d bin -sourcepath src
```

### Running
```
java -cp bin <fully.qualified.ClassName>
```
Example: `java -cp bin com.san.ques.EqualStack`

### Key gotchas
- The original `.classpath` references Lombok 1.16.4 via hardcoded macOS paths (`/Users/sanjeetrai/.m2/...`). This version is incompatible with JDK 21 due to module system restrictions. Use `lombok-1.18.30.jar` from `lib/` instead.
- Use `-proc:none` when compiling non-Lombok files with `lib/*` on the classpath to avoid the old Lombok annotation processor crashing.
- `BracesCheck.java` reads from `input.txt` and `output.txt` in the working directory — run from the repo root (`/workspace`).
- There are no automated tests, no linter, and no CI. "Testing" means compiling and running individual `main()` methods.
