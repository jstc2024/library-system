from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # Auth URLs
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),

    # Student URLs
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/books/', views.books_list, name='books_list'),
    path('student/book/<int:book_id>/', views.book_detail, name='book_detail'),
    path('student/borrow/<int:book_id>/', views.borrow_book, name='borrow_book'),
    path('student/borrowings/', views.my_borrowings, name='my_borrowings'),
    path('student/history/', views.borrow_history, name='borrow_history'),

    # Librarian URLs
    path('librarian/dashboard/', views.librarian_dashboard, name='librarian_dashboard'),
    path('librarian/books/', views.manage_books, name='manage_books'),
    path('librarian/books/add/', views.add_book, name='add_book'),
    path('librarian/books/edit/<int:book_id>/', views.edit_book, name='edit_book'),
    path('librarian/books/delete/<int:book_id>/', views.delete_book, name='delete_book'),
    path('librarian/requests/', views.pending_requests, name='pending_requests'),
    path('librarian/requests/approve/<int:request_id>/', views.approve_request, name='approve_request'),
    path('librarian/requests/reject/<int:request_id>/', views.reject_request, name='reject_request'),
    path('librarian/transactions/', views.all_transactions, name='all_transactions'),
    path('librarian/transactions/return/<int:transaction_id>/', views.return_book, name='return_book'),
    path('librarian/users/', views.manage_users, name='manage_users'),
]
