# ERD Editor & SQL Generator Project

## Overview
This project is a comprehensive web-based application designed to help users create Entity-Relationship Diagrams (ERDs) visually and automatically generate the corresponding SQL code. It bridges the gap between database design and implementation, allowing for real-time validation and export.

## Website Description
The application features a modern, interactive user interface built with React. The main workspace consists of:
- **Canvas Area**: A drag-and-drop interface where users can add Entities, Attributes (Keys, Composite, Multi-valued), and Relations.
- **Tools Panel**: Quick access to create new diagram elements.
- **Properties Panel**: Allows editing of selected elements (names, types, constraints).
- **SQL Preview**: Real-time generation of SQL `CREATE TABLE` statements based on the current diagram state.
- **Top Bar**: Navigation, Save/Load functionality, and Export options (PDF/PNG).

### Key Features
- **Visual Design**: Create entities and connect them with various relationship types (1:1, 1:N, N:M).
- **Advanced Modeling**: Supports Weak Entities, Associative Entities, and Inheritance (Specialization/Generalization).
- **Logic Validation**: The system enforces consistency rules (e.g., proper key migration for relationships).
- **SQL Generation**: Generates PostgreSQL-compatible SQL code.
- **Cloud Storage**: Diagrams are saved to the cloud (Supabase).

## Supported ERD Elements & Relationship Types

### 1. Entities
-   **Strong Entity**: Represents a real-world object with its own identity. It has a Primary Key (PK).
    -   *Example*: `Student` with `Student_ID`.
-   **Weak Entity**: An entity that cannot be identified by its own attributes alone; it depends on a Strong Entity for identification.
    -   *Logic*: The system automatically migrates the PK of the identifying Strong Entity to the Weak Entity as part of its Composite PK.
    -   *Notation*: Connected via a Relation with a **Circle Arrow** (see below).

### 2. Attributes
-   **Simple Attribute**: A standard property (e.g., `Name`, `Age`).
-   **Key Attribute (PK)**: Uniquely identifies an entity instance. Underlined in the diagram.
-   **Composite Attribute**: An attribute composed of multiple sub-parts (e.g., `Address` -> `City`, `Street`).
-   **Multivalued Attribute**: An attribute that can have multiple values (e.g., `Phone_Numbers`).
    -   *Logic*: Converted into a separate table in SQL.

### 3. Relationships & Link Types
The application uses specific connectors to define cardinality and specialized logic:

#### Standard Relationships (The Diamond)
-   **Solid Line**: Represents a standard **"Many"** side of a relationship if there are NO other indicators.
    -   *Binary 1:N*: 
        -   One side has a **Triangle Arrow** (1).
        -   Other side has a **Solid Line** (N).
        -   *Logic*: The PK from the "1" side is migrated as a Foreign Key (FK) to the "N" side table.
    -   *Binary M:N*:
        -   Both sides have **Solid Lines** (or Triangles on neither).
        -   *Logic*: A new Junction Table is created. It contains the PKs of both connected entities as FKs, which together form its Composite PK.

#### Special Connectors

-   **Triangle Arrow (The "1" Side or Inheritance)**
    -   **Context 1: Standard Relation (1:N)**: Represents the "One" side.
    -   **Context 2: Inheritance (IS-A)**: Used to connect a Parent Entity to Child Entities.
        -   *Logic*: The Child Entity inherits the PK of the Parent Entity. The Child's table will have a PK that is ALSO an FK referencing the Parent.
    
-   **Circle Arrow (Identifying / Containment)**
    -   **Context: Weak Entity / 1:1 Containment**: Represents a strong dependency where one entity "contains" another or identifies it.
    -   *Logic*: The "Target" (entity with the Circle connector) provides its PK to the "Source" (entity with the Solid/Triangle connector).
    -   *Example*: `Apartment` (Weak) is in `Building` (Strong). Connection involves a Circle on the `Building` side. `Building_ID` is migrated to `Apartment`.

#### N-ary Relationships
-   The system supports relationships connecting more than 2 entities.
-   *Logic*: Generally treated as an M:N relationship, creating a central table refencing all connected entities.

## Automatic SQL Generation Rules

The "SQL Result" panel automatically converts your visual diagram into PostgreSQL DDL commands.

1.  **Entities -> Tables**:
    -   Each Strong Entity becomes a `CREATE TABLE` statement.
    -   Attributes become columns.
    -   `UUID` is used for IDs by default.

2.  **Weak Entities -> Tables**:
    -   Created as a table.
    -   The Primary Key includes its own partial key AND the Foreign Key from the identifying entity.

3.  **1:N Relationships**:
    -   No separate table is created for the relationship itself.
    -   A **Foreign Key** column is added to the table on the "N" side, referencing the "1" side.

4.  **M:N Relationships**:
    -   A separate **Junction Table** is created named after the relationship (e.g., `ENROLLS`).
    -   It contains FKs to both entities.

5.  **Multivalued Attributes**:
    -   Created as a separate table (e.g., `USER_PHONE`).
    -   Contains the value and an FK referencing the main entity.

## Installation & Setup

To run this project locally, you need to set up both the Backend and Frontend.

### Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **Supabase Account** (for database credentials)

### 1. Backend Setup
1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment (optional but recommended):
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Configure Environment Variables:
    - Create a `.env` file in the `backend` folder.
    - Add your Supabase credentials:
        ```env
        VITE_SUPABASE_URL=your_supabase_url
        VITE_SUPABASE_KEY=your_supabase_anon_key
        ```
5.  Run the server:
    ```bash
    python main.py
    ```
    The backend will start at `http://127.0.0.1:8000`.

### 2. Frontend Setup
1.  Open a new terminal and navigate to the frontend directory:
    ```bash
    cd frontend
    ```
2.  Install dependencies:
    ```bash
    npm install
    ```
3.  Configure Environment Variables:
    - Create a `.env` file (or `.env.local`) in the `frontend` folder if needed.
4.  Run the development server:
    ```bash
    npm run dev
    ```
    The application will be accessible at `http://localhost:5173`.

## Libraries & Technologies

### Backend
-   **FastAPI**: High-performance web framework for building APIs.
-   **Uvicorn**: ASGI web server implementation.
-   **Supabase (Python Client)**: Interaction with the Supabase database.
-   **Pydantic**: Data validation and settings management.
-   **Passlib & Python-Jose**: For authentication and token management.

### Frontend
-   **React**: UI library.
-   **Vite**: Next Generation Frontend Tooling.
-   **Axios**: Promise based HTTP client for the browser and node.js.
-   **React Router**: For client-side routing.
-   **html-to-image / jsPDF**: For exporting diagrams.
