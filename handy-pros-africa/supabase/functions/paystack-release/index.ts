import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2.49.1";

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response(null, { headers: corsHeaders });
  }

  try {
    const { transactionId, action, reason } = await req.json();
    
    console.log(`Processing ${action} request for transaction ${transactionId}`);

    if (!transactionId || !action) {
      return new Response(
        JSON.stringify({ error: 'Missing transactionId or action' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    if (!['release', 'refund'].includes(action)) {
      return new Response(
        JSON.stringify({ error: 'Invalid action. Must be "release" or "refund"' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    const authHeader = req.headers.get('Authorization');
    if (!authHeader) {
      return new Response(
        JSON.stringify({ error: 'No authorization header' }),
        { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    const supabaseClient = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_ANON_KEY') ?? '',
      { global: { headers: { Authorization: authHeader } } }
    );

    const { data: { user }, error: userError } = await supabaseClient.auth.getUser();
    if (userError || !user) {
      console.error('Auth error:', userError);
      return new Response(
        JSON.stringify({ error: 'Unauthorized' }),
        { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Check if user is admin
    const { data: userProfile, error: profileError } = await supabaseClient
      .from('profiles')
      .select('user_type')
      .eq('id', user.id)
      .single();

    if (profileError) {
      console.error('Profile fetch error:', profileError);
    }

    const isAdmin = userProfile?.user_type === 'admin';
    console.log(`User ${user.id} is admin: ${isAdmin}`);

    // Get transaction using admin client to bypass RLS for admin users
    const supabaseAdmin = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    );

    const { data: transaction, error: txError } = await supabaseAdmin
      .from('transactions')
      .select('*')
      .eq('id', transactionId)
      .single();

    if (txError || !transaction) {
      console.error('Transaction fetch error:', txError);
      return new Response(
        JSON.stringify({ error: 'Transaction not found' }),
        { status: 404, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Check authorization: either client or admin
    if (transaction.client_id !== user.id && !isAdmin) {
      console.error(`Unauthorized: user ${user.id} is not client ${transaction.client_id} and not admin`);
      return new Response(
        JSON.stringify({ error: 'Only the client or admin can release or refund payment' }),
        { status: 403, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    if (transaction.status !== 'held') {
      return new Response(
        JSON.stringify({ error: 'Transaction is not in held status' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    if (action === 'release') {
      console.log(`Releasing payment for transaction ${transactionId}`);
      
      // Update transaction status to released
      const { error: updateTxError } = await supabaseAdmin
        .from('transactions')
        .update({ 
          status: 'released',
          release_reason: reason || (isAdmin ? 'Released by admin' : 'Job completed successfully'),
        })
        .eq('id', transactionId);

      if (updateTxError) {
        console.error('Transaction update error:', updateTxError);
        throw updateTxError;
      }

      // Update job status to completed
      const { error: updateJobError } = await supabaseAdmin
        .from('jobs')
        .update({ status: 'completed' })
        .eq('id', transaction.job_id);

      if (updateJobError) {
        console.error('Job update error:', updateJobError);
      }

      console.log(`Payment released successfully for transaction ${transactionId}`);

      return new Response(
        JSON.stringify({
          success: true,
          message: `Payment of ₦${transaction.expert_amount.toLocaleString()} will be transferred to the expert`,
        }),
        { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    } else {
      console.log(`Processing refund for transaction ${transactionId}`);
      
      // Refund via Paystack
      const refundResponse = await fetch('https://api.paystack.co/refund', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${Deno.env.get('PAYSTACK_SECRET_KEY')}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          transaction: transaction.paystack_reference,
          amount: transaction.amount * 100, // Full refund in kobo
        }),
      });

      const refundData = await refundResponse.json();
      console.log('Paystack refund response:', refundData);

      if (!refundData.status) {
        return new Response(
          JSON.stringify({ error: refundData.message || 'Refund failed' }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      const { error: updateTxError } = await supabaseAdmin
        .from('transactions')
        .update({ 
          status: 'refunded',
          release_reason: reason || (isAdmin ? 'Refunded by admin' : 'Client requested refund'),
        })
        .eq('id', transactionId);

      if (updateTxError) {
        console.error('Transaction update error:', updateTxError);
      }

      const { error: updateJobError } = await supabaseAdmin
        .from('jobs')
        .update({ status: 'cancelled' })
        .eq('id', transaction.job_id);

      if (updateJobError) {
        console.error('Job update error:', updateJobError);
      }

      console.log(`Refund processed successfully for transaction ${transactionId}`);

      return new Response(
        JSON.stringify({
          success: true,
          message: `Refund of ₦${transaction.amount.toLocaleString()} has been initiated`,
        }),
        { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }
  } catch (error) {
    console.error('Error:', error);
    return new Response(
      JSON.stringify({ error: 'Internal server error' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});
