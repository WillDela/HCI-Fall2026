import streamlit as st
import pandas as pd
import time
import os

# Create a folder called data in the main project folder
DATA_FOLDER = "data"
if not os.path.exists(DATA_FOLDER):
    os.makedirs(DATA_FOLDER)

# Define CSV file paths for each part of the usability testing
CONSENT_CSV = os.path.join(DATA_FOLDER, "consent_data.csv")
DEMOGRAPHIC_CSV = os.path.join(DATA_FOLDER, "demographic_data.csv")
TASK_CSV = os.path.join(DATA_FOLDER, "task_data.csv")
EXIT_CSV = os.path.join(DATA_FOLDER, "exit_data.csv")

# Each task is a short scenario read out loud to the participant.
# The wording avoids the labels used inside the app (no "log", "save", "goal").
TASK_SCENARIOS = {
    "Task 1: Keep a record of a run": (
        "You just got back from a run. It was 3.1 miles and took you 28 minutes and "
        "30 seconds, and it felt like one of your harder runs. You want to keep a "
        "record of it so you can look back on it later."
    ),
    "Task 2: See how close you are to a weekly target": (
        "You've decided you want to run 12 miles this week. Find out how close you "
        "are to that."
    ),
    "Task 3: Find water on campus": (
        "You're planning a long run around the Modesto Maidique campus this weekend "
        "and you'll want to refill your water bottle along the way. Find out where "
        "you could do that."
    ),
}

# What counts as success for each task (shown to the observer only)
SUCCESS_RULES = {
    "Task 1: Keep a record of a run": "3.1 miles (within 0.1) and 28:30 show up in their run history.",
    "Task 2: See how close you are to a weekly target": "Target shows 12 and they say about 9 miles are left.",
    "Task 3: Find water on campus": "They point to or name at least one fountain on the campus map.",
}

TASK_TIME_LIMIT_SECONDS = 180

# Every rating question uses the same scale so higher always means better
RATING_HELP = "1 = strongly disagree, 5 = strongly agree"

# Exit statements: column name in the CSV -> text shown on screen
EXIT_STATEMENTS = {
    "learned_quickly": "I learned how to use the app quickly.",
    "easy_to_use": "The app was easy to use.",
    "pleasant": "The app looked and felt pleasant.",
    "does_what_expected": "The app does what I'd expect a running tracker to do.",
    "map_clear": "The map was clear and easy to understand.",
    "would_use": "I would use this app to track my own runs.",
}


def save_to_csv(data_dict, csv_file):
    # Convert dict to DataFrame with a single row
    df_new = pd.DataFrame([data_dict])
    if not os.path.isfile(csv_file):
        # If CSV doesn't exist, write with headers
        df_new.to_csv(csv_file, mode='w', header=True, index=False)
    else:
        # Else, we need to append without writing the header!
        df_new.to_csv(csv_file, mode='a', header=False, index=False)


def load_from_csv(csv_file):
    if os.path.isfile(csv_file):
        return pd.read_csv(csv_file)
    else:
        return pd.DataFrame()


def build_combined_results(demographic_df, task_df, exit_df):
    # One row per task attempt, with that participant's screening answers
    # and exit ratings attached, so the whole test fits in one file.
    if task_df.empty:
        return pd.DataFrame()

    combined_df = task_df.rename(columns={"timestamp": "task_timestamp"})

    if not demographic_df.empty:
        demographic_part = demographic_df.drop(columns=["timestamp"])
        combined_df = combined_df.merge(demographic_part, on="participant_id", how="left")

    if not exit_df.empty:
        exit_part = exit_df.drop(columns=["timestamp"])
        combined_df = combined_df.merge(exit_part, on="participant_id", how="left")

    return combined_df


def main():
    st.title("Panthers on the Run: Usability Test")

    home, consent, demographics, tasks, exit_tab, report = st.tabs(["Home", "Consent", "Demographics", "Task", "Exit Questionnaire", "Report"])

    with home:
        st.header("Welcome, Panther!")
        st.write("""
        Thanks for helping us test Panthers on the Run, a running tracker built for FIU runners.

        Here's how the test works:
        1. Sign the consent form (it's quick, like you!).
        2. Tell us a little about yourself and your running.
        3. Try out three short tasks in the tracker while we take notes.
        4. Let us know how it went.
        5. Check out the results report.

        We're testing the app, not you, so there are no wrong answers. No pressure, as we want to help our panthers running community. Let's go!
        """)

    with consent:
        st.header("Consent Form")
        st.write("""
        Before we start, here's the deal:
        - An observer will take notes while you try out Panthers on the Run.
        - We'll track each run you log during the test.
        - The data we collect is only used for this class project.
        - There's no minimum required (distance or time). Every run counts!
        - You can stop at any time, no hard feelings.
        """)

        consent_given = st.checkbox("I agree to take part in this usability test")

        if st.button("Submit Consent"):
            if not consent_given:
                st.error("You need to check the box before we can start.")
            else:
                data_dict = {
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "consent_given": consent_given
                }
                save_to_csv(data_dict, CONSENT_CSV)
                st.success("Thanks! You're good to go. Head to the next tab.")

    with demographics:
        st.header("Demographic Questionnaire")
        st.write("Observer: ask these out loud and type the answers in. Use a code like P1 or P2 so no names are saved.")

        with st.form("demographic_form"):
            participant_id = st.text_input("Participant code (for example P1)")
            age = st.number_input("How old are you?", min_value=1, max_value=100, value=20)
            occupation = st.text_input("What's your major or occupation?")
            in_computer_field = st.radio(
                "Is their major or job in computer science, IT, or a related field?",
                ["No", "Yes"]
            )
            seen_app_before = st.radio(
                "Have they used or seen Panthers on the Run before?",
                ["No", "Yes"]
            )
            run_frequency = st.selectbox(
                "How often do you run?",
                ["Never", "A few times a month", "Weekly", "A few times a week", "Daily"]
            )
            app_comfort = st.slider(
                "How comfortable are you with websites and apps? (1 = not at all, 5 = very)",
                min_value=1, max_value=5, value=3
            )
            familiarity = st.multiselect(
                "Which running apps or watches have you used before?",
                ["Strava", "Coros", "Garmin", "Apple Watch", "Nike Run Club", "Other", "None"]
            )
            other_app = st.text_input("If you picked Other, which app or watch?")

            submitted = st.form_submit_button("Submit Demographics")
            if submitted:
                participant_id = participant_id.strip()
                existing_demographics = load_from_csv(DEMOGRAPHIC_CSV)
                already_saved = (
                    not existing_demographics.empty
                    and participant_id in existing_demographics["participant_id"].astype(str).values
                )

                if participant_id == "":
                    st.error("Enter a participant code like P1 first.")
                elif already_saved:
                    st.error(f"{participant_id} is already saved. Use a new code for a new participant.")
                elif age < 18:
                    st.warning("This participant is under 18, so they can't take part. Thank them and stop here.")
                elif in_computer_field == "Yes":
                    st.warning("This test needs people outside computer science and IT. Thank them and stop here.")
                elif seen_app_before == "Yes":
                    st.warning("This test needs people who haven't seen the app before. Thank them and stop here.")
                else:
                    apps_used = list(familiarity)
                    if "Other" in apps_used and other_app.strip() != "":
                        apps_used.remove("Other")
                        apps_used.append(other_app.strip())

                    data_dict = {
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "participant_id": participant_id,
                        "age": age,
                        "occupation": occupation,
                        "run_frequency": run_frequency,
                        "app_comfort": app_comfort,
                        "familiarity": ", ".join(apps_used)
                    }
                    save_to_csv(data_dict, DEMOGRAPHIC_CSV)

                    confirmation_message = st.empty()
                    confirmation_message.success("Got it, thanks! On to the tasks.")
                    time.sleep(2)
                    confirmation_message.empty()

    with tasks:
        st.header("Task Page")
        st.write(
                "Observers: pick the participant and the task, read the scenario out loud (and hand it over on paper), "
                "hit Start when you finish reading, and hit Stop when they say they're done. "
                f"Each task has a {TASK_TIME_LIMIT_SECONDS // 60}-minute limit. The timer measures how long the task "
                "takes inside the app, not how long a run takes."
            )

        saved_participants = load_from_csv(DEMOGRAPHIC_CSV)
        if saved_participants.empty:
            st.warning("Save a participant on the Demographics tab first.")
            participant_choices = []
        else:
            participant_choices = list(saved_participants["participant_id"].astype(str))

        selected_participant = st.selectbox(
            "Participant",
            participant_choices,
            index=len(participant_choices) - 1 if participant_choices else None
        )

        selected_task = st.selectbox("Select Task", list(TASK_SCENARIOS.keys()))
        st.write("Read to the participant: " + TASK_SCENARIOS[selected_task])
        st.caption("Counts as success: " + SUCCESS_RULES[selected_task])

        if st.button("Start Task Timer"):
            st.session_state["start_time"] = time.time()
            st.info("Timer started. Go, Panther, go!")

        if st.button("Stop Task Timer"):
            if "start_time" in st.session_state:
                task_duration = time.time() - st.session_state["start_time"]
                st.session_state["task_duration"] = task_duration
                st.info(f"Timer stopped: {task_duration:.1f} seconds")
                if task_duration > TASK_TIME_LIMIT_SECONDS:
                    st.warning("That went past the time limit. Mark it No unless they had already finished.")
            else:
                st.error("Start the timer first.")

        success = st.radio(
            "Was the task completed successfully?",
            ["Yes", "Partial", "No"],
            help="Yes = met the success rule alone. Partial = finished with a wrong value or only part of it. No = gave up or ran out of time."
        )
        task_easy_rating = st.slider(
            "Participant rating: \"This task was easy to do.\" (1 = strongly disagree, 5 = strongly agree)",
            min_value=1, max_value=5, value=3
        )
        observer_notes = st.text_area(
            "Observer Notes",
            help="Short lines with a tag: [confused], [wrong turn], [error message], [liked it]. Quote their words when you can."
        )

        if st.button("Save Task Results"):
            duration_value = st.session_state.get("task_duration", None)

            if selected_participant is None:
                st.error("Pick a participant first.")
            else:
                data_dict = {
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "participant_id": selected_participant,
                    "task_name": selected_task,
                    "success": success,
                    "duration_seconds": round(duration_value, 1) if duration_value else "",
                    "task_easy_rating": task_easy_rating,
                    "notes": observer_notes
                }
                save_to_csv(data_dict, TASK_CSV)

                if "start_time" in st.session_state:
                    del st.session_state["start_time"]
                if "task_duration" in st.session_state:
                    del st.session_state["task_duration"]

                confirmation_message = st.empty()
                confirmation_message.success("Task saved!")
                time.sleep(2)
                confirmation_message.empty()

    with exit_tab:
        st.header("Exit Questionnaire")
        st.write("Tell us how Panthers on the Run felt to use. " + RATING_HELP + ".")

        with st.form("exit_form"):
            exit_participant = st.selectbox(
                "Participant",
                participant_choices,
                index=len(participant_choices) - 1 if participant_choices else None,
                key="exit_participant"
            )

            exit_ratings = {}
            for column_name, statement in EXIT_STATEMENTS.items():
                exit_ratings[column_name] = st.slider(
                    statement,
                    min_value=1, max_value=5, value=3,
                    key="exit_" + column_name
                )

            liked_most = st.text_area("What was the easiest part, and what did you like most?")
            confusing_part = st.text_area("What was the most confusing part, or what did you expect that wasn't there?")
            open_feedback = st.text_area("What would you change or add?")

            submitted_exit = st.form_submit_button("Submit Exit Questionnaire")
            if submitted_exit:
                if exit_participant is None:
                    st.error("Pick a participant first.")
                else:
                    data_dict = {
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "participant_id": exit_participant,
                    }
                    data_dict.update(exit_ratings)
                    data_dict["liked_most"] = liked_most
                    data_dict["confusing_part"] = confusing_part
                    data_dict["open_feedback"] = open_feedback
                    save_to_csv(data_dict, EXIT_CSV)

                    confirmation_message = st.empty()
                    confirmation_message.success("Thanks for the feedback fellow Panther!")
                    time.sleep(2)
                    confirmation_message.empty()

    with report:
        st.header("Usability Report - Aggregated Results")

        consent_df = load_from_csv(CONSENT_CSV)
        demographic_df = load_from_csv(DEMOGRAPHIC_CSV)
        task_df = load_from_csv(TASK_CSV)
        exit_df = load_from_csv(EXIT_CSV)

        # Summary numbers
        st.subheader("Quick Stats")
        col_participants, col_success, col_easy, col_would_use = st.columns(4)
        col_participants.metric("Participants", len(demographic_df))
        if not task_df.empty:
            success_rate = (task_df["success"] == "Yes").mean() * 100
            col_success.metric("Tasks Fully Completed", f"{success_rate:.0f}%")
            col_easy.metric("Avg Task Ease (1-5)", f"{task_df['task_easy_rating'].mean():.2f}")
        if not exit_df.empty:
            col_would_use.metric("Avg Would Use (1-5)", f"{exit_df['would_use'].mean():.2f}")

        # Task success by task
        st.subheader("Task Success")
        if not task_df.empty:
            success_counts = task_df.groupby(["task_name", "success"]).size().unstack(fill_value=0)
            st.bar_chart(success_counts, horizontal=True)
        else:
            st.info("No task data available yet.")

        # Average time per task
        st.subheader("Average Time Per Task (seconds)")
        if not task_df.empty:
            task_times = task_df.copy()
            task_times["duration_seconds"] = pd.to_numeric(task_times["duration_seconds"], errors="coerce")
            average_times = task_times.groupby("task_name")["duration_seconds"].mean()
            st.bar_chart(average_times, horizontal=True)
        else:
            st.info("No task data available yet.")

        # How easy people rated each task
        st.subheader("Average Ease Rating Per Task (1 = hard, 5 = easy)")
        if not task_df.empty:
            average_ease = task_df.groupby("task_name")["task_easy_rating"].mean()
            st.bar_chart(average_ease, horizontal=True)
        else:
            st.info("No task data available yet.")

        # Exit questionnaire averages
        st.subheader("Exit Questionnaire Ratings (1 = strongly disagree, 5 = strongly agree)")
        if not exit_df.empty:
            average_ratings = exit_df[list(EXIT_STATEMENTS.keys())].mean()
            st.bar_chart(average_ratings, horizontal=True)
        else:
            st.info("No exit questionnaire data available yet.")

        # Running frequency of testers
        st.subheader("How Often Our Testers Run")
        if not demographic_df.empty:
            frequency_counts = demographic_df["run_frequency"].value_counts()
            st.bar_chart(frequency_counts, horizontal=True)
        else:
            st.info("No demographic data available yet.")

        # Raw data tables
        st.subheader("Raw Data")
        with st.expander("Consent Data"):
            st.dataframe(consent_df)
        with st.expander("Demographic Data"):
            st.dataframe(demographic_df)
        with st.expander("Task Performance Data"):
            st.dataframe(task_df)
        with st.expander("Exit Questionnaire Data"):
            st.dataframe(exit_df)

        # One combined file for the assignment's raw data deliverable
        st.subheader("Download Combined Raw Data")
        combined_df = build_combined_results(demographic_df, task_df, exit_df)
        if combined_df.empty:
            st.info("Save at least one task result to build the combined file.")
        else:
            st.download_button(
                "Download combined CSV",
                combined_df.to_csv(index=False),
                file_name="usability_results.csv",
                mime="text/csv"
            )
            st.download_button(
                "Download combined JSON",
                combined_df.to_json(orient="records", indent=2),
                file_name="usability_results.json",
                mime="application/json"
            )


if __name__ == "__main__":
    main()