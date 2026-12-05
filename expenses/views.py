from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.db import models
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from datetime import date, timedelta
from calendar import monthrange
import json

from .models import Expense, Category, Budget
from .forms import ExpenseForm, CategoryForm, BudgetForm


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def dashboard(request):
    today = date.today()
    first_day = today.replace(day=1)
    last_day = today.replace(day=monthrange(today.year, today.month)[1])

    # Get current month expenses
    expenses = Expense.objects.filter(user=request.user, date__range=[first_day, last_day])

    # Summary stats
    total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or 0
    expense_count = expenses.count()

    # Category breakdown
    category_data = expenses.values('category__name', 'category__icon', 'category__color').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    # Recent expenses
    recent_expenses = Expense.objects.filter(user=request.user).select_related('category')[:10]

    # Monthly trend (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        month_start = today.replace(day=1)
        for _ in range(i):
            month_start = (month_start - timedelta(days=1)).replace(day=1)
        month_end = month_start.replace(day=monthrange(month_start.year, month_start.month)[1])
        month_total = Expense.objects.filter(
            user=request.user,
            date__range=[month_start, month_end]
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'total': float(month_total)
        })

    # Budget alerts
    budgets = Budget.objects.filter(user=request.user).select_related('category')
    budget_alerts = []
    for budget in budgets:
        period_start = get_period_start(budget.period, today)
        period_end = get_period_end(budget.period, today)
        spent = Expense.objects.filter(
            user=request.user,
            category=budget.category,
            date__range=[period_start, period_end]
        ).aggregate(total=Sum('amount'))['total'] or 0
        percentage = (float(spent) / float(budget.amount)) * 100 if budget.amount > 0 else 0
        if percentage >= 80:
            budget_alerts.append({
                'category': budget.category.name,
                'icon': budget.category.icon,
                'spent': float(spent),
                'budget': float(budget.amount),
                'percentage': round(percentage, 1)
            })

    context = {
        'total_expenses': total_expenses,
        'expense_count': expense_count,
        'category_data': list(category_data),
        'recent_expenses': recent_expenses,
        'monthly_data': json.dumps(monthly_data),
        'budget_alerts': budget_alerts,
    }
    return render(request, 'expenses/dashboard.html', context)


def get_period_start(period, today):
    if period == 'weekly':
        return today - timedelta(days=today.weekday())
    elif period == 'monthly':
        return today.replace(day=1)
    else:  # yearly
        return today.replace(month=1, day=1)


def get_period_end(period, today):
    if period == 'weekly':
        return today + timedelta(days=6-today.weekday())
    elif period == 'monthly':
        return today.replace(day=monthrange(today.year, today.month)[1])
    else:  # yearly
        return today.replace(month=12, day=31)


@login_required
def expense_list(request):
    expenses = Expense.objects.filter(user=request.user).select_related('category')

    # Filters
    category_id = request.GET.get('category')
    if category_id:
        expenses = expenses.filter(category_id=category_id)

    date_from = request.GET.get('date_from')
    if date_from:
        expenses = expenses.filter(date__gte=date_from)

    date_to = request.GET.get('date_to')
    if date_to:
        expenses = expenses.filter(date__lte=date_to)

    search = request.GET.get('search')
    if search:
        expenses = expenses.filter(title__icontains=search)

    categories = Category.objects.all()

    context = {
        'expenses': expenses,
        'categories': categories,
        'selected_category': int(category_id) if category_id else None,
        'date_from': date_from,
        'date_to': date_to,
        'search': search,
    }
    return render(request, 'expenses/expense_list.html', context)


@login_required
def expense_create(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, user=request.user)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            messages.success(request, 'Expense added successfully!')
            return redirect('expense_list')
    else:
        form = ExpenseForm(user=request.user)
    return render(request, 'expenses/expense_form.html', {'form': form, 'title': 'Add Expense'})


@login_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated successfully!')
            return redirect('expense_list')
    else:
        form = ExpenseForm(instance=expense, user=request.user)
    return render(request, 'expenses/expense_form.html', {'form': form, 'title': 'Edit Expense'})


@login_required
@require_http_methods(["POST"])
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    expense.delete()
    messages.success(request, 'Expense deleted successfully!')
    return redirect('expense_list')


@login_required
def category_list(request):
    categories = Category.objects.annotate(
        expense_count=Count('expenses', filter=models.Q(expenses__user=request.user))
    ).order_by('name')
    return render(request, 'expenses/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'expenses/category_form.html', {'form': form, 'title': 'Add Category'})


@login_required
def budget_list(request):
    budgets = Budget.objects.filter(user=request.user).select_related('category')
    today = date.today()

    budget_data = []
    for budget in budgets:
        period_start = get_period_start(budget.period, today)
        period_end = get_period_end(budget.period, today)
        spent = Expense.objects.filter(
            user=request.user,
            category=budget.category,
            date__range=[period_start, period_end]
        ).aggregate(total=Sum('amount'))['total'] or 0
        percentage = (float(spent) / float(budget.amount)) * 100 if budget.amount > 0 else 0
        budget_data.append({
            'budget': budget,
            'spent': spent,
            'remaining': float(budget.amount) - float(spent),
            'percentage': round(percentage, 1),
        })

    return render(request, 'expenses/budget_list.html', {'budget_data': budget_data})


@login_required
def budget_create(request):
    if request.method == 'POST':
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.user = request.user
            budget.save()
            messages.success(request, 'Budget created successfully!')
            return redirect('budget_list')
    else:
        form = BudgetForm(user=request.user)
    return render(request, 'expenses/budget_form.html', {'form': form, 'title': 'Set Budget'})


@login_required
def budget_edit(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    if request.method == 'POST':
        form = BudgetForm(request.POST, instance=budget, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Budget updated successfully!')
            return redirect('budget_list')
    else:
        form = BudgetForm(instance=budget, user=request.user)
    return render(request, 'expenses/budget_form.html', {'form': form, 'title': 'Edit Budget'})


@login_required
@require_http_methods(["POST"])
def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    budget.delete()
    messages.success(request, 'Budget deleted successfully!')
    return redirect('budget_list')


@login_required
def api_chart_data(request):
    # Category breakdown for current month
    today = date.today()
    first_day = today.replace(day=1)
    last_day = today.replace(day=monthrange(today.year, today.month)[1])

    expenses = Expense.objects.filter(user=request.user, date__range=[first_day, last_day])

    category_data = expenses.values('category__name', 'category__icon', 'category__color').annotate(
        total=Sum('amount')
    ).order_by('-total')

    labels = [item['category__name'] or 'Uncategorized' for item in category_data]
    data = [float(item['total']) for item in category_data]
    colors = [item['category__color'] or '#6366f1' for item in category_data]

    # Monthly trend (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        month_start = today.replace(day=1)
        for _ in range(i):
            month_start = (month_start - timedelta(days=1)).replace(day=1)
        month_end = month_start.replace(day=monthrange(month_start.year, month_start.month)[1])
        month_total = Expense.objects.filter(
            user=request.user,
            date__range=[month_start, month_end]
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'total': float(month_total)
        })

    monthly_labels = [item['month'] for item in monthly_data]
    monthly_totals = [item['total'] for item in monthly_data]

    return JsonResponse({
        'category': {
            'labels': labels,
            'data': data,
            'colors': colors,
        },
        'monthly': {
            'labels': monthly_labels,
            'data': monthly_totals,
        }
    })