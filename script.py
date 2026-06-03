import os

try:
    import requests
except ModuleNotFoundError:
    requests = None

try:
    import psycopg2
except ModuleNotFoundError:
    psycopg2 = None

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:latest"

DB_CONFIG = {
    "dbname": os.getenv("MOVIE_RECOMMENDER_DB_NAME", "movie_recommender"),
    "user": os.getenv("MOVIE_RECOMMENDER_DB_USER", "postgres"),
    "password": os.getenv("MOVIE_RECOMMENDER_DB_PASSWORD", ""),
    "host": os.getenv("MOVIE_RECOMMENDER_DB_HOST", "localhost"),
    "port": int(os.getenv("MOVIE_RECOMMENDER_DB_PORT", "5432")),
}

GENRES = ["Action", "Sci-Fi", "Horror", "Comedy", "Drama", "Romance", "Thriller", "Fantasy", "Animation"]
MOODS    = ["High-energy", "Laid-back", "Emotional/Tearjerker", "Suspenseful", "Mind-bending", "Feel-good/Comedy"]
CULTURES = ["Any", "American", "European", "East Asian (Korean/Japanese/Chinese)", "South Asian (Bollywood)", "Latin American", "Middle Eastern", "African"]

def ensure_requests_available():
    if requests is None:
        raise RuntimeError("Missing dependency 'requests'. Install it with: pip install requests")

def ensure_psycopg2_available():
    if psycopg2 is None:
        raise RuntimeError("Missing dependency 'psycopg2'. Install it with: pip install psycopg2-binary")

def ensure_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS recommendations (
            id SERIAL PRIMARY KEY,
            genre TEXT NOT NULL,
            mood TEXT NOT NULL,
            culture TEXT NOT NULL,
            favorite TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    cur.close()

def get_db():
    ensure_psycopg2_available()
    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except psycopg2.OperationalError as exc:
        raise RuntimeError(
            "Database connection failed. Set MOVIE_RECOMMENDER_DB_HOST, "
            "MOVIE_RECOMMENDER_DB_PORT, MOVIE_RECOMMENDER_DB_NAME, "
            "MOVIE_RECOMMENDER_DB_USER, and MOVIE_RECOMMENDER_DB_PASSWORD "
            "to valid Postgres credentials."
        ) from exc
    ensure_schema(conn)
    return conn

def pick_from_menu(label, options):
    print(f"\n{label}:")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")

    while True:
        choice = input("Enter number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print("  Invalid choice, try again.")

def prompt_for_favorite_movie():
    while True:
        favorite_movie = input("\nName a movie you loved: ").strip()
        if favorite_movie:
            return favorite_movie
        print("  Please enter a movie title.")

def save_recommendation(genre, mood, culture, favorite, result):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute(
        "INSERT INTO recommendations (genre, mood, culture, favorite, result) VALUES (%s, %s, %s, %s, %s)",
        (genre, mood, culture, favorite, result)
    )
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Saved to history.")

def show_history():
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, genre, mood, culture, favorite, created_at FROM recommendations ORDER BY created_at DESC LIMIT 10")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        print("\nNo history yet.")
        return

    print("\n📋 Last 10 Searches:")
    print("-" * 45)
    for row in rows:
        id_, genre, mood, culture, favorite, created_at = row
        print(f"[{id_}] {created_at.strftime('%Y-%m-%d %H:%M')} | {genre} / {mood} / {culture} | loved: {favorite}")
    print("-" * 45)

    view = input("\nView full result for ID (or press Enter to skip): ").strip()
    if view.isdigit():
        conn = get_db()
        cur  = conn.cursor()
        cur.execute("SELECT result FROM recommendations WHERE id = %s", (int(view),))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            print(f"\n{row[0]}")
        else:
            print("ID not found.")

def configure_database():
    print("\n⚙️  Database Configuration")
    print("-" * 45)
    print("Press Enter to keep the current value.\n")

    fields = [
        ("dbname",   "Database name",  DB_CONFIG["dbname"]),
        ("user",     "Username",        DB_CONFIG["user"]),
        ("password", "Password",        DB_CONFIG["password"]),
        ("host",     "Host",            DB_CONFIG["host"]),
        ("port",     "Port",            str(DB_CONFIG["port"])),
    ]

    for key, label, current in fields:
        display = "********" if key == "password" else current
        val = input(f"  {label} [{display}]: ").strip()
        if val:
            DB_CONFIG[key] = int(val) if key == "port" else val

    print("\n🔌 Testing connection...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.close()
        print("✅ Connection successful. Config updated.")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("   Config was not saved. Check your credentials and try again.")


def build_prompt(genre, mood, culture, favorite_movie, count):
    prompt_lines = [
        f"You are a movie expert. Recommend exactly {count} movies for someone who:",
        f"- Favorite genre: {genre}",
        f"- Preferred film tone: {mood}",
    ]

    if culture != "Any":
        prompt_lines.append(f"- Cultural origin preference: {culture}")

    prompt_lines.extend([
        f"- A movie they loved: {favorite_movie}",
        "",
        "Format each recommendation like this:",
        "1. **Title (Year)** - One sentence on why they'll love it.",
        "",
        "Only list movies. No extra commentary before or after.",
    ])

    return "\n".join(prompt_lines)

def get_recommendations(prompt):
    ensure_requests_available()
    print("\n🎬 Fetching recommendations...\n")
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    }, timeout=30)
    response.raise_for_status()
    return response.json()["response"]

def run_recommendation_flow():
    genre          = pick_from_menu("Pick your favorite genre", GENRES)
    mood           = pick_from_menu("What's your current mood?", MOODS)
    culture        = pick_from_menu("Preferred cultural origin?", CULTURES)
    favorite_movie = prompt_for_favorite_movie()

    while True:
        count = input("How many recommendations? (1-10): ").strip()
        if count.isdigit() and 1 <= int(count) <= 10:
            count = int(count)
            break
        print("  Please enter a number between 1 and 10.")

    prompt = build_prompt(genre, mood, culture, favorite_movie, count)
    result = get_recommendations(prompt)

    print("-" * 45)
    print(result)
    print("-" * 45)

    save_recommendation(genre, mood, culture, favorite_movie, result)

def main():
    while True:
        print("=" * 45)
        print("       🎥  Movie Recommender  🎥")
        print("=" * 45)
        print("\n  1. Get recommendations")
        print("  2. View history")
        print("  3. Configure database")

        while True:
            choice = input("\nChoose: ").strip()
            if choice in {"1", "2", "3"}:
                break
            print("  Please enter 1, 2, or 3.")

        if choice == "2":
            show_history()
        elif choice == "3":
            configure_database()
        else:
            run_recommendation_flow()

        again = input("\nReturn to the main menu? (y/n): ").strip().lower()
        if again != "y":
            print("\nHappy watching! 🍿")
            break

if __name__ == "__main__":
    main()
