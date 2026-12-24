import { useState } from 'react';
import { LuPlus, LuTrash2, LuWallet } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useCreateExpenseCategoryMutation,
  useCreateExpenseMutation,
  useDeleteExpenseMutation,
  useGetExpenseCategoriesQuery,
  useGetExpensesQuery,
} from '@/api/operationsApi';

export function BusinessExpensesPage() {
  const { data: catResp } = useGetExpenseCategoriesQuery();
  const { data: expResp, isLoading } = useGetExpensesQuery();
  const [createCategory] = useCreateExpenseCategoryMutation();
  const [createExpense, { isLoading: creating }] = useCreateExpenseMutation();
  const [deleteExpense] = useDeleteExpenseMutation();

  const categories = catResp?.data ?? [];
  const expenses = expResp?.data ?? [];

  const [catName, setCatName] = useState('');
  const [title, setTitle] = useState('');
  const [amount, setAmount] = useState('');
  const [expenseDate, setExpenseDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [categoryId, setCategoryId] = useState('');
  const [payee, setPayee] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleAddCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!catName.trim()) return;
    await createCategory({ name: catName.trim() }).unwrap();
    setCatName('');
    setFeedback('Expense category added.');
  };

  const handleRecordExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !amount) return;
    setFeedback(null);
    try {
      await createExpense({
        title: title.trim(),
        amount,
        expense_date: expenseDate,
        category: categoryId || null,
        payee: payee.trim(),
      }).unwrap();
      setTitle('');
      setAmount('');
      setPayee('');
      setFeedback('Expense recorded.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to record expense.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Business Expenses</h1>
        <p className="text-sm text-slate-500">
          Track operational expenses by category, date, and payee for P&amp;L visibility.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <Can permission="expenses.manage" scope="tenant">
        <div className="grid gap-4 lg:grid-cols-3">
          <form
            onSubmit={handleRecordExpense}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <LuWallet className="h-4 w-4 text-blue-600" />
              Record Expense
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Expense title (e.g. Shop Rent)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
              />
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="Amount (ETB)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-4">
              <select
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">Uncategorized</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <input
                type="date"
                required
                value={expenseDate}
                onChange={(e) => setExpenseDate(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <input
                type="text"
                value={payee}
                onChange={(e) => setPayee(e.target.value)}
                placeholder="Payee"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={creating}
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                Save Expense
              </button>
            </div>
          </form>

          <form
            onSubmit={handleAddCategory}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="text-base font-bold text-slate-900">Expense Categories</h2>
            <div className="flex gap-2">
              <input
                type="text"
                value={catName}
                onChange={(e) => setCatName(e.target.value)}
                placeholder="Category name"
                className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                <LuPlus className="h-3.5 w-3.5" /> Add
              </button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {categories.map((c) => (
                <span key={c.id} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                  {c.name}
                </span>
              ))}
            </div>
          </form>
        </div>
      </Can>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">Recorded Expenses</h2>
        {isLoading ? (
          <p className="text-xs text-slate-500">Loading expenses...</p>
        ) : expenses.length === 0 ? (
          <p className="text-xs text-slate-500">No expenses recorded yet.</p>
        ) : (
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Date</th>
                <th className="px-3 py-2">Title</th>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2">Payee</th>
                <th className="px-3 py-2">Amount</th>
                <th className="px-3 py-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {expenses.map((exp) => (
                <tr key={exp.id}>
                  <td className="px-3 py-2 text-xs text-slate-500">{exp.expense_date}</td>
                  <td className="px-3 py-2 font-medium text-slate-900">{exp.title}</td>
                  <td className="px-3 py-2 text-xs text-slate-600">{exp.category_name ?? '—'}</td>
                  <td className="px-3 py-2 text-xs text-slate-600">{exp.payee || '—'}</td>
                  <td className="px-3 py-2 font-semibold">
                    {exp.currency} {exp.amount}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <Can permission="expenses.manage" scope="tenant">
                      <button
                        type="button"
                        onClick={() => deleteExpense(exp.id)}
                        className="text-rose-600 hover:text-rose-800"
                      >
                        <LuTrash2 className="h-4 w-4" />
                      </button>
                    </Can>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
