import { useState, useEffect } from 'react';
import { IndianRupee, Download, Calendar } from 'lucide-react';
import { billingAPI } from '../services/api';
import { format } from 'date-fns';

function Billing() {
  const [transactions, setTransactions] = useState([]);
  const [revenue, setRevenue] = useState(null);
  const [period, setPeriod] = useState('today');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTransactions();
    loadRevenue();
  }, [period]);

  const loadTransactions = async () => {
    try {
      setLoading(true);
      const response = await billingAPI.getTransactions({ limit: 50 });
      if (response.data.success) {
        setTransactions(response.data.transactions);
      }
    } catch (error) {
      console.error('Error loading transactions:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadRevenue = async () => {
    try {
      const response = await billingAPI.getRevenue(period);
      if (response.data.success) {
        setRevenue(response.data);
      }
    } catch (error) {
      console.error('Error loading revenue:', error);
    }
  };

  const downloadReceipt = async (transactionId) => {
    try {
      const response = await billingAPI.getReceipt(transactionId);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `receipt_${transactionId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      alert('Error downloading receipt: ' + error.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold text-gray-800">Billing & Revenue</h2>
        <p className="text-gray-600 mt-1">Transaction history and revenue analytics</p>
      </div>

      {/* Revenue Summary */}
      {revenue && (
        <div className="card bg-gradient-to-r from-primary to-secondary text-white">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xl font-semibold">{revenue.period} Revenue</h3>
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="px-4 py-2 bg-white text-gray-800 rounded-lg"
            >
              <option value="today">Today</option>
              <option value="week">This Week</option>
              <option value="month">This Month</option>
              <option value="year">This Year</option>
              <option value="all">All Time</option>
            </select>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <p className="text-white text-opacity-80 text-sm">Total Revenue</p>
              <p className="text-4xl font-bold mt-1">
                ₹{revenue.summary.total_revenue.toFixed(2)}
              </p>
            </div>
            <div>
              <p className="text-white text-opacity-80 text-sm">Transactions</p>
              <p className="text-4xl font-bold mt-1">
                {revenue.summary.total_transactions}
              </p>
            </div>
            <div>
              <p className="text-white text-opacity-80 text-sm">Average Transaction</p>
              <p className="text-4xl font-bold mt-1">
                ₹{revenue.summary.average_transaction.toFixed(2)}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Transactions List */}
      <div className="card">
        <h3 className="text-xl font-semibold text-gray-800 mb-4">Recent Transactions</h3>

        {loading ? (
          <div className="text-center py-12">
            <p className="text-gray-600">Loading transactions...</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    License Plate
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Date
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Amount
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {transactions.map((transaction) => (
                  <tr key={transaction.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      #{transaction.id}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {transaction.vehicle_license_plate}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      {format(new Date(transaction.exit_time), 'MMM dd, yyyy HH:mm')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      {transaction.duration_hours.toFixed(2)}h
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-gray-900">
                      ₹{transaction.total_amount.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`px-2 py-1 text-xs font-semibold rounded ${
                          transaction.payment_status === 'completed'
                            ? 'bg-green-100 text-green-800'
                            : transaction.payment_status === 'pending'
                            ? 'bg-yellow-100 text-yellow-800'
                            : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {transaction.payment_status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <button
                        onClick={() => downloadReceipt(transaction.id)}
                        className="text-primary hover:text-secondary flex items-center"
                      >
                        <Download size={16} className="mr-1" />
                        Receipt
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && transactions.length === 0 && (
          <div className="text-center py-12">
            <IndianRupee className="mx-auto text-gray-400 mb-4" size={48} />
            <p className="text-gray-600">No transactions found</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default Billing;
