from flask import Flask, jsonify
from sqlalchemy import create_engine, text
import pandas as pd
from flask_cors import CORS
from sqlalchemy.exc import OperationalError
from db_connection import get_engine

app = Flask(__name__)
CORS(app)

# Database connection parameters
engine = get_engine()

# Bot registry operating hours configuration (Type 2 bots), all times are in UTC
# For bots with multiple windows, times are relative to the first opening (minute 0)
BOT_REGISTRY_HOURS = {
    "DENIC": {"opening_hour": 11, "closing_hour": 13, "duration_hours": 2},
    "ZDNS": {
        "windows": [
            {"opening_minute": 0, "closing_minute": 15},      # First window: 6pm-6:15pm UTC (minute 0-15)
            {"opening_minute": 120, "closing_minute": 135}    # Second window: 8pm-8:15pm UTC (minute 120-135, 2 hours after first)
        ]
    },
    "RoTLD": {"opening_hour": 21, "closing_hour": 21.5, "duration_hours": 0.5},  # 21:00-21:30 UTC (00:00-00:30 EEST)
    "Verisign": {"opening_hour": 17, "closing_hour": 18, "duration_hours": 1},
    "GoDaddy": {"opening_hour": 19, "closing_hour": 20, "duration_hours": 1},
    "Identity Digital": {"opening_hour": 13.25, "closing_hour": 14.25, "duration_hours": 1},  # 1:15 PM - 2:15 PM UTC
    "PIR": {"opening_hour": 13, "closing_hour": 14, "duration_hours": 1},
}

'''
API end point which returns the Attempts per success for the given time frame. This corresponds to the KPI metrics in the top section of the dashboard.
'''
@app.route("/api/attempts/per/success/<bot>/<start_date>/<end_date>")
def read_attempts_per_success(bot, start_date, end_date):
    try:
        result = 0
        #get the number of successes
        query = text("SELECT COUNT(*) AS count FROM domain WHERE bot = :bot AND is_success = :is_success AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date, "is_success": True})
        successes = df["count"][0]

        #get the number of attempts
        query = text("SELECT SUM(attempts) AS count FROM domain WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        attempts = df["count"][0]

        #get the number of attempts per success
        if (successes > 0):
            result = attempts/successes
        else:
            result = -1

        return jsonify({"result": result})
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500



'''
API end point which returns the median RTT for the given time frame. This corresponds to the KPI metrics in the top section of the dashboard.
'''
@app.route("/api/median/RTT/<bot>/<start_date>/<end_date>")
def read_median_rtt(bot, start_date, end_date):
    try:
        query = text("SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY RTT) AS median_value FROM attempts WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        median_value = df["median_value"][0]
        return jsonify({"result": median_value})
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point which returns the success rate for the given time frame. This corresponds to the KPI metrics in the top section of the dashboard.
'''
@app.route("/api/success/rate/<bot>/<start_date>/<end_date>")
def read_success_rate(bot, start_date, end_date):
    try: 
        result = 0
        #get the number of successes
        query = text("SELECT COUNT(*) AS count FROM domain WHERE bot = :bot AND is_success = :is_success AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date, "is_success": True})
        successes = df["count"][0]
        #get the number of attempted domains
        query = text("SELECT COUNT(*) AS count FROM domain WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        attempts = df["count"][0]
        #get the success rate
        if (attempts > 0):
            result = successes/attempts
        else:
            result = -1
        return jsonify({"result": result * 100})
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the error table. This corresponds to the error section in the dashboard
'''
@app.route("/api/error/<bot>/<start_date>/<end_date>")
def read_error(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM error WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the domain event table. This corresponds to thedomaint event section in the dashboard
'''
@app.route("/api/domain/<bot>/<start_date>/<end_date>")
def read_domain_event(bot, start_date, end_date):
    try: 
        query = text("SELECT * FROM domain_event WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the worker table. This corresponds to the worker section in the dashboard for PIR and Identity Digital
'''
@app.route("/api/workers/<bot>/<start_date>/<end_date>")
def read_workers(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM workers WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500
    

'''
API end point to read successful_creations_by_worker table. This corresponds to the worker section in the dashboard for PIR and Identity Digital
'''
@app.route("/api/successful/creations/by/worker/<bot>/<start_date>/<end_date>")
def read_successful_creations_by_worker(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM successful_creations_by_worker WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the create table. This corresponds to the boxplot of first successful create and last succcessful create
'''
@app.route("/api/create/<bot>/<start_date>/<end_date>")
def read_create(bot, start_date, end_date):
    try: 
        query = text('SELECT * FROM "create" WHERE bot = :bot AND date BETWEEN :start_date AND :end_date')
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the success table. This corresponds to histogram for the successful create commands compared to unsuccessful create commands
'''
@app.route("/api/success/<bot>/<start_date>/<end_date>")
def read_success(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM success WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read the attempts table. This corresponds to histogram for the successful create commands compared to unsuccessful create commands. This also corresponds to the RTT section in the dashboard.
'''
@app.route("/api/attempts/<bot>/<start_date>/<end_date>")
def read_attempts(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM attempts WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        # Handle NaN values by replacing them with None
        df = df.replace({pd.NA: None, float('nan'): None})
        
        # Filter RTT within mean ± 2 standard deviations
        if not df['rtt'].isnull().all():
            mean_rtt = df['rtt'].mean()
            std_rtt = df['rtt'].std()
            if pd.notna(std_rtt) and std_rtt > 0:
                lower = mean_rtt - 2 * std_rtt
                upper = mean_rtt + 2 * std_rtt
                df = df[(df['rtt'] >= lower) & (df['rtt'] <= upper)]
        rows = df.to_dict(orient="records")
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500
    

'''
API end point to read the success_fail_drop_time table. This corresponds to histogram for the successful create
commands compared to unsuccessful create commands. 
'''
@app.route("/api/drop_times/<bot>/<start_date>/<end_date>")
def read_drop_times(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM success_fail_drop_time WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:  
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500

'''
API end point to read date_table. This is only relevant to type 3 bots.
'''
@app.route("/api/date/table/<bot>/<start_date>/<end_date>")
def read_date_table(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM date_table WHERE bot = :bot AND date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API end point to read domain table. This is mostly relevant to type 3 bots.
'''
@app.route("/api/domain/type/3/<bot>/<start_date>/<end_date>")
def read_domain(bot, start_date, end_date):
    try:
        query = text("SELECT DISTINCT domain, available_timestamp FROM domain WHERE bot = :bot AND date BETWEEN :start_date AND :end_date AND available_timestamp != 'NaN'")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500

'''
API end point to read whois table. This is mostly relevant to OpenProvider and Nominet
'''
@app.route("/api/whois/<bot>/<start_date>/<end_date>")
def read_whois(bot, start_date, end_date):
    try:
        query = text("SELECT * FROM whois WHERE bot = :bot AND drop_time_date BETWEEN :start_date AND :end_date")
        df = pd.read_sql(query, engine, params = {"bot": bot, "start_date" : start_date, "end_date": end_date})
        # Convert time to string because time objects cannot be JSON serialised.
        for col in ['drop_time', 'whois_sent_time', 'drop_time_date']:
            if col in df.columns:
                df[col] = df[col].astype(str)
        rows = df.to_dict(orient="records")  
        return jsonify(rows)
    except Exception as e:
        # Rollback/cleanup is handled automatically by SQLAlchemy
        return jsonify({"error": str(e)}), 500


'''
API endpoint that returns the most recent date with data for a given bot.
This sets the default date ranges in the frontend.
'''
@app.route("/api/recent/date/<bot>")
def get_recent_date(bot):
    try:
        query = text("SELECT MAX(date) as latest_date FROM domain WHERE bot = :bot")
        df = pd.read_sql(query, engine, params={"bot": bot})
        latest_date = df["latest_date"][0]
        
        if latest_date is None:
            return jsonify({"latest_date": None})
        
        return jsonify({"latest_date": str(latest_date)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


'''
API endpoint that returns the registry operating hours for a given bot.
Used to display vertical lines on the "Count of Successful Creates After Registry Opens" graph.
'''
@app.route("/api/registry/hours/<bot>")
def get_registry_hours(bot):
    try:
        if bot in BOT_REGISTRY_HOURS:
            return jsonify(BOT_REGISTRY_HOURS[bot])
        else:
            return jsonify({"error": f"Bot '{bot}' not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)