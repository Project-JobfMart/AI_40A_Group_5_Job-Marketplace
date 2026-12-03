from app import create_app

app = create_app()  # Call the factory to build the app

if __name__ == "__main__":
    app.run(debug=True)  # Start the development server (turn debug OFF in production)
