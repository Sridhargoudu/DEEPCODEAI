"""
Parallel Subagent Execution Engine for DeepCode AI.
Executes independent subagents (e.g. RepoAnalyzer, SecurityAgent, TestRunner) concurrently and merges their results into state.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any
from deepcode.agents.base import BaseSubagent
from deepcode.logging.logger import logger

def execute_subagents_parallel(
    agents_with_prompts: List[tuple[BaseSubagent, str]]
) -> Dict[str, Any]:
    """
    Execute multiple subagents in parallel using a ThreadPoolExecutor.
    Returns a merged dictionary of outputs keyed by agent name.
    """
    logger.log_decision(
        "ParallelEngine",
        f"Launching parallel execution for {len(agents_with_prompts)} subagents: {[a[0].name for a in agents_with_prompts]}"
    )
    
    merged_results = {}
    
    with ThreadPoolExecutor(max_workers=len(agents_with_prompts)) as executor:
        future_to_agent = {
            executor.submit(agent.run, prompt): agent.name
            for agent, prompt in agents_with_prompts
        }
        
        for future in as_completed(future_to_agent):
            agent_name = future_to_agent[future]
            try:
                result = future.result()
                merged_results[agent_name] = result
                logger.log_decision("ParallelEngine", f"Subagent '{agent_name}' completed parallel execution successfully.")
            except Exception as ex:
                logger.log_failure(agent_name, f"Parallel execution failed: {str(ex)}")
                merged_results[agent_name] = {
                    "agent_name": agent_name,
                    "content": f"Parallel execution error: {str(ex)}",
                    "status": "FAILED"
                }

    return merged_results
