from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from functools import wraps
from datetime import timedelta

from .models import Book, Transaction, BorrowRequest, UserProfile
from .forms import RegistrationForm, LoginForm, BookForm, SearchForm


def is_student(user):
    try:
        return user.profile.role == 'student'
    except:
        return False

def is_librarian(user):
    try:
        return user.profile.role == 'librarian'
    except:
        return False

def student_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not is_student(request.user):
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

def librarian_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not is_librarian(request.user):
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

def home(request):
    if request.user.is_authenticated:
        if is_student(request.user):
            return redirect('student_dashboard')
        elif is_librarian(request.user):
            return redirect('librarian_dashboard')
        else:
            return redirect('logout')
    return redirect('login')

def register(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name']
            )
            profile = UserProfile.objects.create(
                user=user,
                role=form.cleaned_data['role'],
                phone_number=form.cleaned_data.get('phone_number', ''),
                program_of_study=form.cleaned_data.get('program_of_study', '')
            )
            login(request, user)
            return redirect('home')
    else:
        form = RegistrationForm()

    return render(request, 'auth/register.html', {'form': form})

def user_login(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(username=form.cleaned_data['username'], password=form.cleaned_data['password'])
            if user is not None:
                login(request, user)
                return redirect('home')
            else:
                form.add_error(None, 'Invalid username or password')
    else:
        form = LoginForm()

    return render(request, 'auth/login.html', {'form': form})

@login_required(login_url='login')
def user_logout(request):
    logout(request)
    return redirect('login')

@login_required(login_url='login')
def profile(request):
    return render(request, 'auth/profile.html')

@student_required
def student_dashboard(request):
    borrowed_books = Transaction.objects.filter(user=request.user, status='Borrowed')
    returned_books = Transaction.objects.filter(user=request.user, status='Returned')
    pending_requests = BorrowRequest.objects.filter(user=request.user, status='pending').count()

    context = {
        'borrowed_count': borrowed_books.count(),
        'returned_count': returned_books.count(),
        'pending_requests': pending_requests,
        'recent_borrowed': borrowed_books[:5]
    }
    return render(request, 'student/dashboard.html', context)

@student_required
def books_list(request):
    books = Book.objects.filter(available_copies__gt=0)
    form = SearchForm(request.GET or None)

    if form.is_valid() and form.cleaned_data['query']:
        query = form.cleaned_data['query']
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )

    paginator = Paginator(books, 10)
    page_number = request.GET.get('page')
    books = paginator.get_page(page_number)

    context = {'books': books, 'form': form}
    return render(request, 'student/books_list.html', context)

@student_required
def book_detail(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    user_transaction = Transaction.objects.filter(user=request.user, book=book, status='Borrowed').first()
    user_request = BorrowRequest.objects.filter(user=request.user, book=book, status='pending').first()
    can_borrow = book.available_copies > 0 and not Transaction.objects.filter(user=request.user, status='Borrowed').exists()

    context = {
        'book': book,
        'user_transaction': user_transaction,
        'user_request': user_request,
        'can_borrow': can_borrow
    }
    return render(request, 'student/book_detail.html', context)

@student_required
def borrow_book(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    if request.method == 'POST':
        unreturned = Transaction.objects.filter(user=request.user, status='Borrowed').exists()

        if unreturned:
            return render(request, 'student/book_detail.html', {
                'book': book,
                'error': 'You must return your previous book before borrowing another.'
            })

        existing_request = BorrowRequest.objects.filter(user=request.user, book=book, status='pending').exists()
        if existing_request:
            return render(request, 'student/book_detail.html', {
                'book': book,
                'error': 'You already have a pending request for this book.'
            })

        if book.available_copies <= 0:
            return render(request, 'student/book_detail.html', {
                'book': book,
                'error': 'This book is not available right now.'
            })

        BorrowRequest.objects.create(user=request.user, book=book)
        return render(request, 'student/book_detail.html', {
            'book': book,
            'success': 'Your borrow request has been submitted for approval.'
        })

    return redirect('book_detail', book_id=book_id)

@student_required
def my_borrowings(request):
    borrowed_books = Transaction.objects.filter(user=request.user, status='Borrowed').order_by('-date_borrowed')
    paginator = Paginator(borrowed_books, 10)
    page_number = request.GET.get('page')
    borrowed_books = paginator.get_page(page_number)

    context = {'borrowed_books': borrowed_books}
    return render(request, 'student/my_borrowings.html', context)

@student_required
def borrow_history(request):
    returned_books = Transaction.objects.filter(user=request.user, status='Returned').order_by('-date_returned')
    paginator = Paginator(returned_books, 10)
    page_number = request.GET.get('page')
    returned_books = paginator.get_page(page_number)

    context = {'returned_books': returned_books}
    return render(request, 'student/history.html', context)

@librarian_required
def librarian_dashboard(request):
    total_books = Book.objects.count()
    total_copies = Book.objects.aggregate(total=Sum('total_copies'))['total'] or 0
    available_copies = Book.objects.aggregate(available=Sum('available_copies'))['available'] or 0
    pending_requests = BorrowRequest.objects.filter(status='pending').count()
    total_transactions = Transaction.objects.count()

    context = {
        'total_books': total_books,
        'total_copies': total_copies,
        'available_copies': available_copies,
        'pending_requests': pending_requests,
        'total_transactions': total_transactions
    }
    return render(request, 'librarian/dashboard.html', context)

@librarian_required
def manage_books(request):
    books = Book.objects.all()
    form = SearchForm(request.GET or None)

    if form.is_valid() and form.cleaned_data['query']:
        query = form.cleaned_data['query']
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )

    paginator = Paginator(books, 10)
    page_number = request.GET.get('page')
    books = paginator.get_page(page_number)

    context = {'books': books, 'form': form}
    return render(request, 'librarian/manage_books.html', context)

@librarian_required
def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('manage_books')
    else:
        form = BookForm()

    context = {'form': form, 'action': 'Add'}
    return render(request, 'librarian/book_form.html', context)

@librarian_required
def edit_book(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    if request.method == 'POST':
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            return redirect('manage_books')
    else:
        form = BookForm(instance=book)

    context = {'form': form, 'book': book, 'action': 'Edit'}
    return render(request, 'librarian/book_form.html', context)

@librarian_required
def delete_book(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    if request.method == 'POST':
        book.delete()
        return redirect('manage_books')

    context = {'book': book}
    return render(request, 'librarian/delete_book.html', context)

@librarian_required
def pending_requests(request):
    requests = BorrowRequest.objects.filter(status='pending').order_by('-request_date')
    paginator = Paginator(requests, 10)
    page_number = request.GET.get('page')
    requests = paginator.get_page(page_number)

    context = {'requests': requests}
    return render(request, 'librarian/pending_requests.html', context)

@librarian_required
def approve_request(request, request_id):
    borrow_request = get_object_or_404(BorrowRequest, pk=request_id)

    if request.method == 'POST':
        book = borrow_request.book
        if book.available_copies > 0:
            borrow_request.status = 'approved'
            borrow_request.approval_date = timezone.now()
            borrow_request.approved_by = request.user
            borrow_request.save()

            book.available_copies -= 1
            book.save()

            Transaction.objects.create(
                user=borrow_request.user,
                book=book,
                status='Borrowed'
            )

            return redirect('pending_requests')
        else:
            return render(request, 'librarian/approve_request.html', {
                'borrow_request': borrow_request,
                'error': 'Book is not available'
            })

    context = {'borrow_request': borrow_request}
    return render(request, 'librarian/approve_request.html', context)

@librarian_required
def reject_request(request, request_id):
    borrow_request = get_object_or_404(BorrowRequest, pk=request_id)

    if request.method == 'POST':
        borrow_request.status = 'rejected'
        borrow_request.save()
        return redirect('pending_requests')

    context = {'borrow_request': borrow_request}
    return render(request, 'librarian/reject_request.html', context)

@librarian_required
def all_transactions(request):
    transactions = Transaction.objects.all().order_by('-date_borrowed')
    form = SearchForm(request.GET or None)

    if form.is_valid() and form.cleaned_data['query']:
        query = form.cleaned_data['query']
        transactions = transactions.filter(
            Q(book__title__icontains=query) |
            Q(user__username__icontains=query)
        )

    paginator = Paginator(transactions, 15)
    page_number = request.GET.get('page')
    transactions = paginator.get_page(page_number)

    context = {'transactions': transactions, 'form': form}
    return render(request, 'librarian/all_transactions.html', context)

@librarian_required
def return_book(request, transaction_id):
    transaction = get_object_or_404(Transaction, pk=transaction_id)

    if request.method == 'POST':
        transaction.status = 'Returned'
        transaction.date_returned = timezone.now().date()
        transaction.save()

        book = transaction.book
        book.available_copies += 1
        book.save()

        return redirect('all_transactions')

    context = {'transaction': transaction}
    return render(request, 'librarian/return_book.html', context)

@librarian_required
def manage_users(request):
    users = User.objects.filter(profile__role='student')
    form = SearchForm(request.GET or None)

    if form.is_valid() and form.cleaned_data['query']:
        query = form.cleaned_data['query']
        users = users.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query)
        )

    paginator = Paginator(users, 15)
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)

    context = {'users': users, 'form': form}
    return render(request, 'librarian/manage_users.html', context)