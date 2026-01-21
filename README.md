# Startup–Investor Connect using Machine Learning

A full-stack, explainable, ML-assisted platform that helps startups and investors discover and connect with each other based on structured compatibility, semantic similarity, and transparent scoring.

This project is designed as a **decision-support system**, not a black-box prediction engine, and is suitable for use as a **final-year major project**.

---

## Project Motivation

Startup–investor discovery today is largely:
- Manual
- Network-driven
- Biased
- Inefficient

Startups struggle to find relevant investors, while investors are overwhelmed with mismatched opportunities.  
This project addresses that gap by providing a **standardized, explainable recommendation system** that assists discovery without automating or replacing human decisions.

---

## Project Objectives

- Enable startups and investors to create structured profiles
- Match startups and investors based on multi-factor compatibility
- Provide **ranked recommendations** instead of binary decisions
- Ensure **explainability** for every recommendation
- Support **cold-start scenarios** (no historical data required)
- Build a scalable foundation for interaction-driven discovery

---

## Problem Formulation

- **Problem Type:** Recommendation / Ranking
- **Not:** Classification or Regression
- **Approach:** Hybrid (Rule-based + ML similarity)
- **ML Role:** Feature representation and semantic similarity
- **Decision Authority:** Deterministic, weighted scoring logic

The system outputs **ranked matches with explanations**, not predictions such as “funded / not funded”.

---

## Key Features Implemented (Current)

### Backend
- Startup & Investor registration
- Secure authentication using JWT
- Profile storage using MySQL
- Hybrid recommendation engine
- Semantic similarity using Sentence Transformers
- Deterministic weighted scoring
- Detailed explanation generation for each match

### Machine Learning
- Sentence embeddings using **MiniLM**
- Cosine similarity for semantic alignment
- ML used only as a **supporting component**
- No training or fine-tuning required

### Explainability
For every recommendation, the system explains:
- Sector alignment
- Funding range compatibility
- Stage suitability
- Business model alignment
- Risk–stage compatibility
- Pitch ↔ thesis thematic similarity

---

## Example Output

For a given startup or investor, the system returns:
- A **ranked list** of compatible profiles
- A **compatibility score (0–100)**
- A **factor-wise breakdown**
- A **human-readable explanation**

This allows users to understand *why* a match is recommended.

---

## Technology Stack

### Backend
- Python
- Flask
- MySQL
- JWT Authentication

### Machine Learning
- Sentence Transformers (`all-MiniLM-L6-v2`)
- NumPy
- Scikit-learn (cosine similarity)

### Frontend
- HTML
- CSS
- JavaScript

---

## Cold-Start Handling

The system is designed to work even when:
- No historical interaction data exists
- Very few users are present

In such cases, recommendations rely entirely on **content-based matching** using profile attributes and semantic similarity.

---

## Security & Best Practices

- Passwords are hashed using `bcrypt`
- Authentication is handled via JWT
- Database access is abstracted and controlled

---

## Why This Is a Major Project

This project demonstrates:
- Full-stack system design
- Responsible ML usage
- Explainable AI principles
- Data modeling and validation
- Backend–frontend integration
- Academic defensibility

The contribution lies in **system architecture and design correctness**, not in black-box ML complexity.

---

## Planned Enhancements (Next Phase)

- Discovery feed (card-based browsing)
- Interaction tracking (interested / skipped)
- Mutual match logic
- Adaptive ranking using interaction feedback
- Evaluation and ablation studies

These will be implemented **without changing the core recommendation engine**.

---

## Team & Collaboration

This project is developed as a **team effort**, with version control and collaboration managed through GitHub.

---

## Project Status

**Current Stage:**  
Core backend  
Recommendation engine  
Explainability  
Authentication  
Frontend forms  

Discovery feed and interaction layers in progress

---

## License

This project is developed for academic purposes.





