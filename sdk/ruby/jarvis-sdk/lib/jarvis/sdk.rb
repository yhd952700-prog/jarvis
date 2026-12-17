# frozen_string_literal: true

require_relative "sdk/version"
require_relative "sdk/client"
require_relative "sdk/errors"
require_relative "sdk/resources/agents"
require_relative "sdk/resources/memory"
require_relative "sdk/resources/knowledge"

module Jarvis
  module SDK
    class Error < StandardError; end

    # Creates a new Jarvis SDK client.
    #
    # @param api_key [String] Your Jarvis API key
    # @param options [Hash] Additional configuration options
    # @option options [String] :base_url Base URL for the API
    # @option options [Integer] :timeout Request timeout in seconds
    # @option options [Integer] :max_retries Maximum number of retries
    # @return [Jarvis::SDK::Client]
    def self.new(api_key, **options)
      Client.new(api_key: api_key, **options)
    end
  end
end
